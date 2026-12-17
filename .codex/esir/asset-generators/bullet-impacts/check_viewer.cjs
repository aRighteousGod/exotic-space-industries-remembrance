// Function-level viewer regression with real PNG bounds; not browser playback.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

async function main() {
  const root = path.resolve(process.argv[2]);
  const html = fs.readFileSync(path.join(root, 'review/index.html'), 'utf8');
  assert(!/__PILOT_DATA__|__TIMELINES__|__ANIMATIONS__/.test(html));
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const record = JSON.parse(fs.readFileSync(path.join(root, 'review/review-data.json'), 'utf8'));
  let loadedImages = 0, draws = 0, cases = 0;
  const context2d = {
    fillRect() {}, fillText() {}, save() {}, restore() {}, beginPath() {}, rect() {}, clip() {},
    drawImage(image, sx, sy, sw, sh, dx, dy, dw, dh) {
      assert(image && image.width && image.height, 'Image was not loaded');
      assert([sx, sy, sw, sh, dx, dy, dw, dh].every(Number.isFinite));
      assert(sx >= 0 && sy >= 0 && sw > 0 && sh > 0 && dw > 0 && dh > 0);
      assert(sx + sw <= image.width && sy + sh <= image.height, 'Sprite exceeds atlas bounds: ' + image.source);
      draws++;
    }
  };
  const elements = {};
  for (const [key, value] of Object.entries({family: 'all', background: '2', speed: '1', variant: 'alternate', scale: '1', pattern: 'single'})) {
    elements[key] = {value, append() {}};
  }
  elements.stage = {width: 1240, height: 760, getContext: () => context2d};
  for (const key of ['status', 'pause', 'step', 'restart', 'standard-length']) elements[key] = {textContent: ''};
  class LocalImage {
    set src(relative) {
      this.source = relative;
      let bytes;
      if (relative.startsWith('data:image/png;base64,')) {
        bytes = Buffer.from(relative.slice('data:image/png;base64,'.length), 'base64');
      } else {
        const imagePath = path.resolve(root, 'review', relative);
        assert(imagePath.startsWith(root + path.sep), 'Image escapes retained output');
        bytes = fs.readFileSync(imagePath);
      }
      assert.equal(bytes.subarray(1, 4).toString(), 'PNG');
      this.width = bytes.readUInt32BE(16);
      this.height = bytes.readUInt32BE(20);
      loadedImages++;
      this.onload();
    }
  }
  const context = vm.createContext({
    document: {querySelector: selector => elements[selector.slice(1)], getElementById: id => elements[id], createElement: () => ({})},
    Image: LocalImage, performance: {now: () => 0}, requestAnimationFrame() {}
  });
  vm.runInContext(script, context);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(vm.runInContext('loaded', context), true, elements.status.textContent);
  assert.equal(loadedImages, 99);
  for (const family of ['all', ...record.families.map(f => f.key)]) {
    elements.family.value = family;
    for (const pattern of ['single', 'sustained', 'rapid']) {
      elements.pattern.value = pattern;
      for (const variant of ['a', 'b', 'alternate']) {
        elements.variant.value = variant;
        for (const scale of ['.25', '1', '2']) {
          elements.scale.value = scale;
          for (const tick of [0, 6, 11, 12, 23, 24, 35, 36, 47, 48, 80, 180, 360]) {
            vm.runInContext(`time=${tick};draw()`, context);
            assert.equal(elements.stage.height, 62 + 232 * (family === 'all' ? 11 : 1));
            cases++;
          }
        }
      }
    }
  }
  elements.pause.onclick();
  assert.equal(vm.runInContext('running', context), false);
  elements.step.onclick();
  assert.equal(vm.runInContext('time', context), 361);
  elements.restart.onclick();
  assert.equal(vm.runInContext('time', context), 0);
  assert(draws > 0);
  const result = {passed: true, scope: 'Node function-level checks; no browser or visual playback', loaded_images: loadedImages,
    control_frame_cases: cases, bounded_sprite_draws: draws, initialization: true, pause_step_restart: true, browser_playback_reviewed: false};
  if (!process.argv.includes('--stdout-only')) {
    fs.writeFileSync(path.join(root, 'review/node-viewer-check.json'), JSON.stringify(result, null, 2) + '\n');
  }
  console.log(JSON.stringify(result));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
