import assert from 'node:assert/strict';
import test from 'node:test';
import rig from '../../characters/altangee-ribbon/rig.draft.json' with { type: 'json' };
import { PARAMS } from '../../studio/packages/runtime/src/engine/rig.js';
import { createRig } from './rig.mjs';
import { sampleExpression } from './motion.mjs';

const engine = createRig(rig);
const neutral = Object.fromEntries(PARAMS.map(p => [p.id,p.def]));
function dy(x,y,pose) {
  const w = engine.baseWeights(x,y,0);
  return engine.deformBase(x,y,w,{...neutral,...pose},{gain:0,bunL:[0,0],bunR:[0,0]},[])[1] - y;
}
test('each eyebrow pivots about its own centre with the fringe pinned', () => {
  assert.ok(dy(535,401,{browAngle:1})>2);
  assert.ok(dy(716,399,{browAngle:1})>2);
  assert.ok(dy(514,406,{browAngle:1})< -2);
  assert.ok(dy(738,403,{browAngle:1})< -2);
  assert.ok(dy(525,404,{browBias:1})< -5);
  assert.ok(dy(726,401,{browBias:1})>5);
  assert.equal(dy(557,399,{browY:1,browAngle:1}),0);
});
test('closed mouth deforms without dragging the spoken vowel', () => {
  const posed=dy(638,615,{lipFrown:1});
  assert.ok(posed < -6);
  assert.equal(dy(638,615,{lipFrown:1,mouthOpen:.5}),dy(638,615,{mouthOpen:.5}));
});
test('surprise widens the live eye mesh while leaving automatic blinks in control', () => {
  const pose=sampleExpression('surprised',.25);
  assert.ok(pose.eyeWide>.9);
  assert.equal(pose.lidClose,undefined);
});
