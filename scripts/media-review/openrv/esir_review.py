"""ESIR extension loaded only by the private review launcher. Embedded Python/std lib."""
from bisect import bisect_right
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import traceback

from rv import commands as c, extra_commands as x, qtutils
from PySide6 import QtCore, QtWidgets

REVIEW = None
DIRECTORY = None
STATE = None
WINDOW = None
HUD = None
TIMER = None
BINDINGS = {}
LAST_HUD = None
CLOSE_FILTER = None


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    pending = Path(str(path) + '.partial')
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    pending.replace(path)


def prop(node, name, values, kind='int', width=1):
    path = node + '.' + name
    if not c.propertyExists(path):
        c.newProperty(path, {'int': c.IntType, 'float': c.FloatType, 'string': c.StringType}[kind], width)
    {'int': c.setIntProperty, 'float': c.setFloatProperty, 'string': c.setStringProperty}[kind](path, values, True)


def set_view(node, context=None):
    # RV remembers a separate playhead per view. ESIR comparisons must retain the
    # identified instant and loop when changing layout or entering a crop.
    frame, first, last, fps = context or (c.frame(), c.inPoint(), c.outPoint(), c.fps())
    c.stop()
    c.setViewNode(node)
    c.setFPS(fps)
    c.setInPoint(first)
    c.setOutPoint(last)
    c.setFrame(frame)


def source_group(source, ordinal):
    if source['kind'] == 'video':
        node = c.addSourceVerbose([source['path']])
        info = c.sourceMediaInfo(node)
        if [info['width'], info['height']] != source['dimensions']:
            raise ValueError('Viewer failed to decode the video at its probed dimensions; exact-frame CLI remains available')
        prop(node, 'group.rangeStart', [1])
        return c.nodeGroup(node)
    paths = [Path(f['path']) for f in source['frames']]
    # Explicit one-image inputs avoid RV's negative-frame interpretation of names
    # such as purge-playback-048.png. An EDL references originals without copies.
    inputs = []
    c.addSourceBegin()
    try:
        for index, path in enumerate(paths):
            node = c.addSourceVerbose([path.as_posix()])
            BINDINGS[node] = {'source': ordinal, 'index': index}
            info = c.sourceMediaInfo(node)
            if [info['width'], info['height']] != source['dimensions']:
                raise ValueError('Viewer did not decode original image: ' + str(path))
            prop(node, 'group.rangeStart', [1])
            prop(node, 'group.fps', [float(Fraction(source['fps']))], 'float')
            prop(node, 'cut.in', [1])
            prop(node, 'cut.out', [1])
            inputs.append(c.nodeGroup(node))
    finally:
        c.addSourceEnd()
    sequence = c.newNode('RVSequenceGroup')
    c.setNodeInputs(sequence, inputs)
    return sequence


def make_graph():
    sources = REVIEW.get('viewer_sources', REVIEW['sources'])
    fps = Fraction(sources[0]['fps'])
    alignment = REVIEW.get('alignment')
    maps = []
    if alignment:
        # The comparison is an explicitly recorded display map over common coverage.
        # Original MP4 PTS remain authoritative, including variable-rate inputs.
        lo, hi = map(Fraction, alignment['overlap'])
        count = int((hi - lo) * fps)
        if count < 1:
            raise ValueError('Aligned coverage is shorter than a viewer timeline frame')
        for source, offset in zip(sources, alignment['offsets']):
            times = [Fraction(f['time']) for f in source['frames']]
            maps.append([bisect_right(times, lo + Fraction(i, fps) + Fraction(offset)) - 1 for i in range(count)])
    else:
        maps = [sources[0]['timeline']['input_indices']]
    outputs = []
    for ordinal, source in enumerate(sources):
        group = source_group(source, ordinal)
        if len(sources) == 1 and source['kind'] == 'video':
            outputs.append(group)
            continue
        retime_group = c.newNode('RVRetimeGroup', 'esirRetime' + str(ordinal))
        c.setNodeInputs(retime_group, [group])
        node = next(n for n in c.nodesInGroup(retime_group) if c.nodeType(n) == 'RVRetime')
        prop(node, 'explicit.active', [1])
        prop(node, 'explicit.firstOutputFrame', [1])
        prop(node, 'explicit.inputFrames', [i + 1 for i in maps[ordinal]])
        prop(node, 'output.fps', [float(fps)], 'float')
        outputs.append(retime_group)
    layout = c.newNode('RVLayoutGroup', 'esirLayout')
    c.setNodeInputs(layout, outputs)
    prop(layout, 'layout.mode', ['row'], 'string')
    stack = c.newNode('RVStackGroup', 'esirStack')
    c.setNodeInputs(stack, outputs)
    c.setViewNode(layout if len(outputs) > 1 else outputs[0])
    c.setFPS(float(fps))
    c.setFrame(1)
    c.setInPoint(1)
    c.setOutPoint(len(maps[0]))
    return {'maps': maps, 'fps': str(fps), 'outputs': outputs, 'layout': layout, 'stack': stack, 'bindings': BINDINGS,
            'view': dict(REVIEW['view']), 'review_id': REVIEW['review_id']}


def save():
    STATE['view'].update(frame=c.frame(), in_frame=c.inPoint(), out_frame=c.outPoint(), view_node=c.viewNode(),
                         speed=c.fps() / float(Fraction(STATE['fps'])))
    c.saveSession(str(DIRECTORY / 'session.rv'))
    write(DIRECTORY / 'viewer-state.json', STATE)


def status():
    f = c.frame()
    rows = []
    for source, mapping in zip(REVIEW['sources'], STATE['maps']):
        if 1 <= f <= len(mapping):
            i = mapping[f - 1]
            record = source['frames'][i]
            rows.append({'index': i, 'sample': record.get('sample'), 'tick': record.get('tick'),
                         'time': record['time'], 'phase': record.get('observation', {}).get('phase'),
                         'held': f > 1 and mapping[f - 2] == i})
    return {'review_id': REVIEW['review_id'], 'frame': f, 'start': c.frameStart(), 'end': c.frameEnd(),
            'playing': c.isPlaying(), 'fps': c.fps(), 'sources': rows, 'view': STATE['view'],
            'in_frame': c.inPoint(), 'out_frame': c.outPoint(), 'view_node': c.viewNode(),
            'loaded_sources': c.sourcesAtFrame(f), 'evaluated_source_frame': x.sourceFrame(f),
            'evaluated_media': [c.sourceMediaInfo(n)['file'] for n in c.sourcesAtFrame(f)]}


def apply(request):
    command = request['command']
    source_index = request.get('source', 0)
    mapping = STATE['maps'][source_index]
    if command == 'play':
        if any(s.get('variable_rate') for s in REVIEW['sources']):
            raise ValueError('Variable timestamp playback is unqualified. Step exact decoded frames; their source PTS are shown. No constant-rate substitute is played.')
        c.play()
    elif command == 'pause':
        c.stop()
    elif command in ('step', 'sample'):
        direction = request.get('direction', 1)
        if direction not in (-1, 1):
            raise ValueError('direction must be -1 or 1')
        c.stop()
        frame = c.frame()
        if command == 'step':
            frame += direction
        else:
            current = mapping[frame - 1]
            frame += direction
            while 1 <= frame <= len(mapping) and mapping[frame - 1] == current:
                frame += direction
        c.setFrame(max(1, min(len(mapping), frame)))
    elif command in ('seek', 'loop'):
        indices = request['indices']
        frames = [i + 1 for i, value in enumerate(mapping) if value in indices]
        if not frames:
            raise ValueError('Selected source frame is outside this viewer comparison coverage')
        c.stop()
        c.setFrame(frames[0])
        if command == 'loop':
            c.setInPoint(frames[0])
            c.setOutPoint(frames[-1])
    elif command == 'bookmark':
        phase = request['phase']
        indices = [f['index'] for f in REVIEW['sources'][source_index]['frames'] if f.get('observation', {}).get('phase') == phase]
        if not indices:
            raise ValueError('No captured phase named ' + phase)
        apply({'command': 'loop', 'source': source_index, 'indices': indices})
    elif command == 'speed':
        speed = request['value']
        if speed not in (0.25, 0.5, 1, 2):
            raise ValueError('Supported speeds: 0.25, 0.5, 1, 2')
        c.setFPS(float(Fraction(STATE['fps'])) * speed)
        STATE['view']['speed'] = speed
    elif command == 'zoom':
        value = request['value']
        if value == 'fit':
            x.frameImage()
        elif value in (1, 2, 4):
            # The built-in viewer pixel-relative scaling respects device pixel ratio.
            from pymu import MuSymbol
            scale = MuSymbol('rvui.computePixelRelativeScale')(float(value), False)
            MuSymbol('rvui.setPixelRelativeScale')(scale, float(value))
        else:
            raise ValueError('Zoom must be fit, 1, 2, or 4')
        c.setFiltering(9728)
        STATE['view']['zoom'] = value
    elif command == 'pan':
        x.setTranslation(tuple(request['value']))
        STATE['view']['pan'] = request['value']
    elif command == 'comparison':
        value = request['value']
        if value == 'side-by-side':
            prop(STATE['layout'], 'layout.mode', ['row'], 'string')
            set_view(STATE['layout'])
        elif value in ('wipe', 'overlay', 'difference'):
            set_view(STATE['stack'])
            c.setStringProperty('#RVStack.composite.type', ['difference' if value == 'difference' else 'over'], True)
            from pymu import MuSymbol
            if (value == 'wipe') != c.isModeActive('wipe'):
                MuSymbol('rvui.toggleWipe')()
        else:
            raise ValueError('Comparison must be side-by-side, wipe, overlay, or difference')
        STATE['view']['comparison'] = value
    elif command == 'crop':
        # RVFormat is evaluated within a source group, not as an arbitrary
        # downstream image filter. Separate nodes reference the same original
        # files, so the full-scene branch stays intact without copying images.
        crop = request['value']
        width, height = REVIEW['sources'][source_index]['dimensions']
        if crop is None:
            set_view(STATE['layout'] if len(STATE['outputs']) > 1 else STATE['outputs'][0])
            STATE['view']['crop'] = None
            return status()
        if len(crop) != 4 or any(type(v) is not int for v in crop) or not (0 <= crop[0] < crop[2] <= width and 0 <= crop[1] < crop[3] <= height):
            raise ValueError('Crop must be inside original image coordinates')
        context = (c.frame(), c.inPoint(), c.outPoint(), c.fps())
        branches = STATE.setdefault('crop_source_branches', {})
        if str(source_index) not in branches:
            before = set(c.nodesOfType('RVFileSource'))
            group = source_group(REVIEW.get('viewer_sources', REVIEW['sources'])[source_index], source_index)
            formats = [n for s in set(c.nodesOfType('RVFileSource')) - before
                       for n in c.nodesInGroup(c.nodeGroup(s)) if c.nodeType(n) == 'RVFormat']
            retime = c.newNode('RVRetimeGroup')
            c.setNodeInputs(retime, [group])
            node = next(n for n in c.nodesInGroup(retime) if c.nodeType(n) == 'RVRetime')
            prop(node, 'explicit.active', [1])
            prop(node, 'explicit.firstOutputFrame', [1])
            prop(node, 'explicit.inputFrames', [i + 1 for i in STATE['maps'][source_index]])
            prop(node, 'output.fps', [float(Fraction(STATE['fps']))], 'float')
            layout = c.newNode('RVLayoutGroup')
            c.setNodeInputs(layout, [STATE['outputs'][source_index], retime])
            prop(layout, 'layout.mode', ['row'], 'string')
            branches[str(source_index)] = {'formats': formats, 'layout': layout, 'output': retime}
            STATE['bindings'].update(BINDINGS)
        branch = branches[str(source_index)]
        for node in branch['formats']:
            for name, value in [('xmin', crop[0]), ('xmax', crop[2]), ('ymin', height - crop[3]), ('ymax', height - crop[1]), ('active', 1)]:
                prop(node, 'crop.' + name, [value])
        set_view(branch['layout'], context)
        STATE['view']['crop'] = crop
    elif command == 'annotate':
        if request.get('text'):
            add_annotation(request['text'])
        else:
            c.activateMode('annotate_mode')
    elif command == 'snapshot':
        path = (DIRECTORY / request.get('name', 'viewer-frame.png')).resolve()
        if path.parent != DIRECTORY.resolve() or path.suffix.lower() != '.png' or path.exists():
            raise ValueError('Snapshot needs a new PNG basename inside this review')
        c.exportCurrentFrame(str(path))
    elif command in ('save', 'close'):
        c.stop()
        save()
        if command == 'close':
            QtCore.QTimer.singleShot(150, WINDOW.close)
    elif command != 'status':
        raise ValueError('Unknown command')
    c.redraw()
    return status()


def add_annotation(text):
    """An ordinary RVPaint text annotation, retained by the standard .rv writer."""
    import uuid
    info = x.sourceMetaInfoAtFrame(c.frame())
    paint = next(n for n in c.nodesInGroup(c.nodeGroup(info['node'])) if c.nodeType(n) == 'RVPaint')
    frame = info['frame']
    component = 'text:esir:' + str(frame) + ':' + uuid.uuid4().hex
    node = paint + '.' + component
    for key, values, kind, width in [
        ('position', [-0.45, 0.35], 'float', 2), ('color', [1.0, 0.8, 0.2, 1.0], 'float', 4),
        ('size', [0.02], 'float', 1), ('scale', [1.0], 'float', 1), ('rotation', [0.0], 'float', 1),
        ('spacing', [0.8], 'float', 1), ('font', [''], 'string', 1), ('text', [text], 'string', 1),
        ('origin', [''], 'string', 1), ('startFrame', [frame], 'int', 1), ('duration', [1], 'int', 1),
        ('mode', [0], 'int', 1), ('debug', [0], 'int', 1), ('softDeleted', [0], 'int', 1)]:
        prop(node, key, values, kind, width)
    order = paint + '.frame:' + str(frame) + '.order'
    existing = c.getStringProperty(order) if c.propertyExists(order) else []
    prop(paint, 'frame:' + str(frame) + '.order', existing + [component], 'string')
    prop(paint, 'paint.show', [1])


def dispatch(path):
    path = Path(path).resolve()
    if path.parent != (DIRECTORY / 'support' / 'commands').resolve():
        raise ValueError('Command outside assigned review')
    request = read(path)
    response = {'review_id': REVIEW['review_id'], 'nonce': request.get('nonce')}
    try:
        if request['review_id'] != REVIEW['review_id'] or request['nonce'] != path.stem:
            raise ValueError('Command review identity mismatch')
        response.update(apply(request))
    except Exception:
        response['error'] = traceback.format_exc()
    write(path.with_suffix('.response.json'), response)


def build_ui():
    global HUD, TIMER
    dock = QtWidgets.QDockWidget('ESIR media review', WINDOW)
    dock.setObjectName('esirReviewDock')
    panel = QtWidgets.QWidget(dock)
    layout = QtWidgets.QVBoxLayout(panel)
    # A wrapping QLabel changes its height-for-width as frame numbers, phases
    # and HOLD/capture text change. That resizes RV's viewport during playback.
    # Reserve logical rows once; long metadata remains selectable and scrollable.
    HUD = QtWidgets.QPlainTextEdit(panel)
    HUD.setReadOnly(True)
    HUD.setAccessibleName('Review status')
    HUD.setTabChangesFocus(True)
    HUD.setLineWrapMode(QtWidgets.QPlainTextEdit.NoWrap)
    HUD.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
    HUD.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOn)
    rows = 1 + len(REVIEW['sources']) + int(any(s.get('variable_rate') for s in REVIEW['sources']))
    height = (rows * HUD.fontMetrics().lineSpacing() + 2 * HUD.document().documentMargin()
              + 2 * HUD.frameWidth() + HUD.horizontalScrollBar().sizeHint().height())
    HUD.setFixedHeight(int(height + 0.999))
    layout.addWidget(HUD)
    controls = QtWidgets.QHBoxLayout()
    for title, command, extra in [('Play', 'play', {}), ('Pause', 'pause', {}), ('Previous tick/frame', 'step', {'direction': -1}),
                                   ('Next tick/frame', 'step', {'direction': 1}), ('Previous sample', 'sample', {'direction': -1}),
                                   ('Next sample', 'sample', {'direction': 1}), ('Save session', 'save', {})]:
        button = QtWidgets.QPushButton(title)
        button.clicked.connect(lambda checked=False, cmd=command, data=extra: ui_apply({'command': cmd, **data}))
        controls.addWidget(button)
    layout.addLayout(controls)
    options = QtWidgets.QHBoxLayout()
    for title, command, values in [('Speed', 'speed', [0.25, 0.5, 1, 2]), ('Zoom', 'zoom', ['fit', 1, 2, 4]),
                                    ('Compare', 'comparison', ['side-by-side', 'wipe', 'overlay', 'difference'])]:
        options.addWidget(QtWidgets.QLabel(title))
        combo = QtWidgets.QComboBox()
        for value in values:
            combo.addItem(str(value), value)
        combo.setCurrentIndex(values.index(1) if command == 'speed' else 0)
        combo.activated.connect(lambda index, cb=combo, cmd=command: ui_apply({'command': cmd, 'value': cb.itemData(index)}))
        options.addWidget(combo)
    phases = list(dict.fromkeys(f.get('observation', {}).get('phase') for f in REVIEW['sources'][0]['frames']))
    for phase in filter(None, phases):
        button = QtWidgets.QPushButton(phase)
        button.clicked.connect(lambda checked=False, p=phase: ui_apply({'command': 'bookmark', 'phase': p}))
        options.addWidget(button)
    layout.addLayout(options)
    navigation = QtWidgets.QHBoxLayout()
    selector = QtWidgets.QComboBox()
    selector.addItems(['sample', 'tick', 'time', 'timeline frame'])
    entry = QtWidgets.QLineEdit()
    entry.setPlaceholderText('Exact sample/tick, seconds (or fraction), or timeline frame')
    jump = QtWidgets.QPushButton('Go')
    jump.clicked.connect(lambda: ui_jump(selector.currentText(), entry.text()))
    navigation.addWidget(selector)
    navigation.addWidget(entry)
    navigation.addWidget(jump)
    crop_entry = QtWidgets.QLineEdit()
    crop_entry.setPlaceholderText('Crop: left,top,right,bottom')
    crop_button = QtWidgets.QPushButton('Crop + full scene')
    crop_button.clicked.connect(lambda: ui_crop(crop_entry.text()))
    reset_crop = QtWidgets.QPushButton('Full scene')
    reset_crop.clicked.connect(lambda: ui_apply({'command': 'crop', 'value': None}))
    navigation.addWidget(crop_entry)
    navigation.addWidget(crop_button)
    navigation.addWidget(reset_crop)
    layout.addLayout(navigation)
    dock.setWidget(panel)
    WINDOW.addDockWidget(QtCore.Qt.BottomDockWidgetArea, dock)
    TIMER = QtCore.QTimer(WINDOW)
    TIMER.timeout.connect(update_hud)
    TIMER.start(50)
    update_hud()


def ui_apply(request):
    try:
        apply(request)
    except Exception as error:
        QtWidgets.QMessageBox.warning(WINDOW, 'ESIR review command', str(error))


def ui_crop(value):
    try:
        ui_apply({'command': 'crop', 'value': [int(v.strip()) for v in value.split(',')]})
    except ValueError as error:
        QtWidgets.QMessageBox.warning(WINDOW, 'ESIR crop', str(error))


def ui_jump(kind, value):
    try:
        source = REVIEW['sources'][0]
        if kind == 'timeline frame':
            frame = int(value)
            if not 1 <= frame <= len(STATE['maps'][0]):
                raise ValueError('Timeline frame outside coverage')
            c.stop()
            c.setFrame(frame)
            return
        if kind == 'time':
            time = Fraction(value)
            indices = [f['index'] for f in source['frames'] if Fraction(f['time']) <= time < Fraction(f['time']) + Fraction(f['duration'])]
        else:
            indices = [f['index'] for f in source['frames'] if f.get(kind) == int(value)]
        if len(indices) != 1:
            raise ValueError('Requested sample/tick/time is missing or ambiguous')
        apply({'command': 'seek', 'indices': indices})
    except Exception as error:
        QtWidgets.QMessageBox.warning(WINDOW, 'ESIR navigation', str(error))


def update_hud():
    global LAST_HUD
    if STATE is None:
        return
    if any(s.get('variable_rate') for s in REVIEW['sources']) and c.isPlaying():
        c.stop()
    data = status()
    lines = [f"ESIR {REVIEW['review_id'][:12]} | timeline frame {data['frame']} | displayed time {float(Fraction(data['frame'] - 1, Fraction(STATE['fps']))):.6f}s"]
    if any(s.get('variable_rate') for s in REVIEW['sources']):
        lines.append('VARIABLE TIMESTAMPS: exact source frames only; continuous playback unverified and disabled')
    for i, row in enumerate(data['sources']):
        original = REVIEW['sources'][i]['identities'][0]
        lines.append(f"Source {i}: {Path(original['path']).name} [{original['sha256'][:12]}] | index {row['index']} | sample {row['sample']} | tick {row['tick']} | source time {float(Fraction(row['time'])):.6f}s | {'HOLD' if row['held'] else 'capture/frame'} | {row['phase'] or 'phase unknown'}")
    overlay = '\n'.join(lines)
    if overlay != LAST_HUD:
        scroll = HUD.horizontalScrollBar().value()
        vertical_scroll = HUD.verticalScrollBar().value()
        HUD.setPlainText(overlay)
        HUD.horizontalScrollBar().setValue(scroll)
        HUD.verticalScrollBar().setValue(vertical_scroll)
        x.displayFeedback(overlay, 3600.0)
        LAST_HUD = overlay


def initialize():
    global STATE, WINDOW, CLOSE_FILTER
    try:
        WINDOW = qtutils.sessionWindow()
        if WINDOW is None:
            QtCore.QTimer.singleShot(100, initialize)
            return
        state_path = DIRECTORY / 'viewer-state.json'
        if (DIRECTORY / 'session.rv').exists() and state_path.exists():
            STATE = read(state_path)
            if STATE['review_id'] != REVIEW['review_id']:
                raise ValueError('Saved session identity mismatch')
            if not all(c.nodeExists(n) for n in STATE['outputs']):
                QtCore.QTimer.singleShot(100, initialize)
                return
            # Session graph creation precedes asynchronous media readiness. Do not
            # overwrite the saved view with RV's temporary default sequence.
            try:
                infos = {node: c.sourceMediaInfo(node) for node in c.nodesOfType('RVFileSource')}
                if any(not info for info in infos.values()):
                    raise IndexError('Media loading')
            except Exception:
                QtCore.QTimer.singleShot(100, initialize)
                return
            for node, binding in STATE.get('bindings', {}).items():
                source = REVIEW.get('viewer_sources', REVIEW['sources'])[binding['source']]
                path = source['frames'][binding['index']]['path']
                if Path(infos[node]['file']) != Path(path):
                    c.setSourceMedia(node, [Path(path).as_posix()])
            view = STATE['view']
            c.setViewNode(view.get('view_node', STATE['outputs'][0]))
            c.setFPS(float(Fraction(STATE['fps'])) * view.get('speed', 1))
            c.setInPoint(view.get('in_frame', 1))
            c.setOutPoint(view.get('out_frame', len(STATE['maps'][0])))
            c.setFrame(view.get('frame', 1))
        else:
            STATE = make_graph()
        c.setSessionName('ESIR ' + REVIEW['review_id'][:12] + ' | ' + REVIEW['name'])
        c.setFiltering(9728)
        if any(s.get('variable_rate') for s in REVIEW['sources']):
            c.defineMinorMode('esir-vfr-inspection', None, 0)
            c.bind('esir-vfr-inspection', 'global', 'play-start', block_vfr_play, 'Keep variable timestamps in exact-frame inspection mode')
            c.activateMode('esir-vfr-inspection')
        build_ui()
        save()
        CLOSE_FILTER = CloseFilter(WINDOW)
        WINDOW.installEventFilter(CLOSE_FILTER)
        QtWidgets.QApplication.instance().aboutToQuit.connect(shutdown)
        write(DIRECTORY / 'support' / 'ready.json', status())
    except Exception:
        write(DIRECTORY / 'support' / 'ready.json', {'error': traceback.format_exc()})


def shutdown():
    try:
        write(DIRECTORY / 'support' / 'closed.json', {'review_id': REVIEW['review_id'], 'closed': True})
    except Exception:
        write(DIRECTORY / 'support' / 'shutdown-error.json', {'error': traceback.format_exc()})


class CloseFilter(QtCore.QObject):
    def eventFilter(self, watched, event):
        if event.type() == QtCore.QEvent.Close and STATE is not None:
            try:
                save()
            except Exception:
                write(DIRECTORY / 'support' / 'shutdown-error.json', {'error': traceback.format_exc()})
                return True
        return False


def block_vfr_play(event):
    c.stop()
    x.displayFeedback('VFR timing unqualified: inspect exact presentation frames; playback disabled', 5.0)
    event.reject()


def start():
    global REVIEW, DIRECTORY
    REVIEW = read(os.environ['ESIR_REVIEW_MANIFEST'])
    if REVIEW['review_id'] != os.environ['ESIR_REVIEW_ID']:
        raise ValueError('Review environment identity mismatch')
    DIRECTORY = Path(REVIEW['directory'])
    (DIRECTORY / 'support' / 'closed.json').unlink(missing_ok=True)
    QtCore.QTimer.singleShot(250, initialize)
