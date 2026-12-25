/* Game time: everything that waits or moves runs through here, so it can be sped up or skipped. */
const jobs = new Set(); export const clock = { speed: 1, rate: 1 };
export const tween = (ms, fn = () => {}) => new Promise(done => { fn(0); jobs.add({ t: 0, ms, fn, done }); });
export const wait = ms => tween(ms);
export const advance = dt => { for (const j of [...jobs]) { j.t += dt * clock.speed * clock.rate; const k = j.ms > 0 ? Math.min(1, j.t / j.ms) : 1; j.fn(k); if (k >= 1) { jobs.delete(j); j.done(); } } };
export const ease = k => k * (2 - k);
