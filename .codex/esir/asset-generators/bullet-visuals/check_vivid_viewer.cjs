// Offline viewer function checks; this is not browser playback acceptance.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const html = fs.readFileSync(process.argv[2], 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
let draws = 0, loaded = 0;
const ctx = {
  fillRect() {}, save() {}, restore() {}, beginPath() {}, rect() {}, clip() {},
  fillText() {}, moveTo() {}, lineTo() {}, stroke() {},
  drawImage(image, x, y, w, h, dx, dy, dw, dh) {
    assert(image.complete, 'Drawing an unloaded atlas');
    assert(x >= 0 && y >= 0 && x + w <= image.width && y + h <= image.height, 'Atlas frame outside source');
    assert([dx, dy, dw, dh].every(Number.isFinite));
    draws++;
  },
};
function element(value = '') {
  return {value, textContent: '', appendChild(option) {if (!this.value) this.value = option.value;}};
}
const elements = {ground: element(), design: element('current'), view: element('pose'),
  zoom: element('1'), speed: element('1'), pause: element(), step: element(), status: element(),
  canvas: {width: 1440, height: Number(html.match(/<canvas[^>]*height="(\d+)"/)[1]), getContext() {return ctx;}}};
class LocalImage {
  set src(value) {
    assert(value.startsWith('data:image/png;base64,'));
    const bytes = Buffer.from(value.split(',')[1], 'base64');
    assert(bytes.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])));
    this.width = bytes.readUInt32BE(16); this.height = bytes.readUInt32BE(20);
    assert(this.width > 0 && this.height > 0);
    this.complete = true; loaded++;
    setImmediate(() => this.onload());
  }
}
const context = vm.createContext({Image: LocalImage, Promise, Math,
  document: {getElementById(id) {assert(elements[id], id); return elements[id];}, createElement() {return element();}},
  requestAnimationFrame() {}});
vm.runInContext(script, context);
setImmediate(() => {
  const families = vm.runInContext('keys.slice()', context);
  assert(families.length === 8 && families.includes('compound'), 'Include the approved compound body comparison');
  assert(loaded === families.length * 4, 'Expected previous/current flight/residue atlases');
  assert(elements.canvas.height === families.length * 150);
  assert(elements.status.textContent.startsWith('Loaded all '+families.length+' families'));
  let cases = 0;
  const lengths=vm.runInContext('keys.map(k=>data[k].current.flight.count)',context);
  const ticks=[...new Set([0,1,7,8,11,12, ...lengths.flatMap(n=>[n-2,n-1,n,n+1,2*n-1,2*n,2*n+1])])];
  for (const ground of ['Sand', 'Concrete', 'Near-white', 'Dark'])
    for (const design of ['before', 'current'])
      for (const view of ['pose', 'single', 'burst'])
        for (const zoom of ['1', '4'])
          for (const speed of ['1', '0.25'])
            for (const frame of ticks) {
              Object.assign(elements.ground, {value: ground}); elements.design.value = design;
              elements.view.value = view; elements.zoom.value = zoom; elements.speed.value = speed;
              vm.runInContext(`tick=${frame};draw()`, context); cases++;
            }
  elements.pause.onclick(); elements.step.onclick();
  assert(draws > cases * families.length);
  process.stdout.write(JSON.stringify({passed: true, loaded_atlases: loaded, control_frame_cases: cases,
    valid_sprite_draws: draws, native_loop_lengths: lengths, reviewed_ticks: ticks, browser_playback: false}) + '\n');
});
