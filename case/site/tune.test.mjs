// Self-check for the serial demux in tune.html:  node case/site/tune.test.mjs
import assert from 'node:assert';
import {readFileSync} from 'node:fs';
const src = readFileSync(new URL('./tune.html', import.meta.url), 'utf8').split('// demux:start')[1].split('// demux:end')[0];
const makeDemux = new Function(src + 'return makeDemux;')();
const frames = [], lines = [];
const feed = makeDemux(b => frames.push(...b), l => lines.push(l));
feed(Uint8Array.from([0xAD, ...Buffer.from('rot 1 2')]));          // stray EOF, line split across chunks
feed(Uint8Array.from([...Buffer.from(' 3 4 5\r\n'), 0xAB, 1, 0xAC]));
feed(Uint8Array.from([0xAD, 2, 0xAD, ...Buffer.from('err\n')]));   // escaped EOF stays inside the frame
assert.deepEqual(lines, ['rot 1 2 3 4 5', 'err']);
assert.deepEqual(frames, [0xAB, 1, 0xAC, 0xAD, 2, 0xAD]);
console.log('ok');

// Cross-slider checks for the radio settings.
const csrc = readFileSync(new URL('./tune.html', import.meta.url), 'utf8').split('// checks:start')[1].split('// checks:end')[0];
const checks = new Function(csrc + 'return checks;')();
const ok = {host_min: 6, host_max: 12, host_lat: 30, host_to: 400, split_int: 6, split_lat: 30, split_to: 400};
assert.deepEqual(checks(ok, {host: [12]}, 15), []);                                        // ZMK defaults, Mac at 15 ms
assert.equal(checks({...ok, host_max: 5}, null, 12)[0][0], 'err');                          // max < min
assert.equal(checks({...ok, split_to: 40}, null, 12)[0][0], "err");                         // 400 ms < 7.5 ms * 31 * 2
assert.equal(checks({...ok, host_lat: 60, host_max: 40}, null, 12)[0][0], 'err');           // 50 ms * 61 * 2 > 4 s
assert.equal(checks({...ok, host_max: 80, host_lat: 30, host_to: 3200}, null, 12)[0][0], 'warn'); // 100 ms * 31 > 2 s
assert.deepEqual(checks(ok, {host: [12]}, 12), []);                                       // 12 ms on a 15 ms link is fine
assert.match(checks(ok, {host: [12]}, 8)[0][1], /送信間隔/);                                // far faster than the host link
console.log('ok checks');
