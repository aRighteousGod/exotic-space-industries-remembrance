"""Frame custody and witnessed adoption; never infer completion from a PNG alone."""
import hashlib
import json
from pathlib import Path
import shutil


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class FrameJournal:
    def __init__(self, root, contract, folders, frames):
        self.root = Path(root).resolve()
        self.path = self.root/'frame-journal.json'
        self.folders = tuple(folders)
        self.frames = tuple(frames)
        self.contract = json.loads(json.dumps(contract))
        if self.path.exists():
            self.record = json.loads(self.path.read_text())
            if self.record['contract'] != self.contract or self.record['folders'] != list(self.folders):
                raise ValueError('Render inputs changed; use a fresh output revision')
            if self.record['frames'] != list(self.frames):
                raise ValueError('Frame mapping changed')
            for frame, rows in self.record['complete'].items():
                if int(frame) not in self.frames or set(rows) != set(self.folders):
                    raise ValueError('Invalid recorded frame/pass inventory')
                for folder, row in rows.items():
                    path = self.frame_path(folder, int(frame))
                    if not path.is_file() or digest(path) != row['sha256']:
                        raise ValueError('Recorded frame changed or disappeared: '+str(path))
        else:
            if any(list((self.root/folder).glob('*.png')) for folder in self.folders):
                raise ValueError('Existing frames have no journal; preserve them as incomplete evidence')
            self.record = {'schema': 1, 'contract': self.contract, 'folders': list(self.folders),
                           'frames': list(self.frames), 'complete': {}}
            self.save()

    def frame_path(self, folder, frame):
        path = (self.root/folder/f'{frame:04d}.png').resolve()
        if not path.is_relative_to(self.root):
            raise ValueError('Frame escaped output directory')
        return path

    def save(self):
        temporary = self.path.with_suffix('.pending.json')
        temporary.write_text(json.dumps(self.record, indent=2)+'\n')
        temporary.replace(self.path)

    def pending(self):
        return [frame for frame in self.frames if str(frame) not in self.record['complete']]

    def complete(self, frame, inspect_png):
        if frame not in self.frames or str(frame) in self.record['complete']:
            raise ValueError('Unexpected completed frame')
        # Called only after Blender returns successfully from this frame, including
        # compositor/denoiser output. A killed frame is rendered again on resume.
        rows = {}
        for folder in self.folders:
            path = self.frame_path(folder, frame)
            rows[folder] = {'sha256': digest(path), **inspect_png(path)}
        self.record['complete'][str(frame)] = rows
        self.save()

    def adopt(self, frame, sources, evidence, inspect_png):
        """Copy an externally witnessed complete frame, retaining its provenance.

        The caller must validate the source render contract and completion witness.
        A PNG's existence alone is insufficient. Partial copies can be retried only
        when their bytes match the same witnessed source.
        """
        if frame not in self.frames or str(frame) in self.record['complete']:
            raise ValueError('Unexpected adopted frame')
        if set(sources)!=set(self.folders) or not evidence:
            raise ValueError('Adoption needs every pass and an explicit completion witness')
        rows={}
        for folder,source in sources.items():
            path=Path(source['path'])
            if digest(path)!=source['sha256']:
                raise ValueError('Adopted source changed: '+str(path))
            rows[folder]={'sha256':source['sha256'],**inspect_png(path)}
            target=self.frame_path(folder,frame)
            if target.exists() and digest(target)!=source['sha256']:
                raise ValueError('Different unjournaled frame at adoption target: '+str(target))
        for folder,source in sources.items():
            target=self.frame_path(folder,frame)
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():shutil.copyfile(source['path'],target)
            if digest(target)!=source['sha256']:
                raise ValueError('Copied frame differs from witnessed source')
        self.record.setdefault('adopted',{})[str(frame)]={'sources':sources,'evidence':evidence}
        self.record['complete'][str(frame)]=rows
        self.save()
