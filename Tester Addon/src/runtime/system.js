/**
 * The tick scheduler behind system.run / runTimeout / runInterval / runJob.
 * Tasks queued during a tick always fire on a later tick, matching Bedrock —
 * this is what makes `system.run` loops safe instead of infinite.
 */
export class SystemScheduler {
  constructor(ctx) {
    this.ctx = ctx;
    this.currentTick = 0;
    this.tasks = new Map();
    this.jobs = new Map();
    this.nextId = 1;
    this.waiters = [];
  }

  _add(task) {
    const id = this.nextId++;
    this.tasks.set(id, task);
    return id;
  }

  run(callback) {
    return this._add({ kind: 'run', callback, dueTick: this.currentTick + 1 });
  }

  runTimeout(callback, tickDelay = 0) {
    return this._add({ kind: 'timeout', callback, dueTick: this.currentTick + Math.max(1, tickDelay) });
  }

  runInterval(callback, tickInterval = 1) {
    const interval = Math.max(1, tickInterval);
    return this._add({ kind: 'interval', callback, interval, dueTick: this.currentTick + interval });
  }

  clearRun(runId) {
    if (!this.tasks.delete(runId)) this.jobs.delete(runId);
  }

  runJob(generator) {
    const id = this.nextId++;
    this.jobs.set(id, generator);
    return id;
  }

  clearJob(jobId) { this.jobs.delete(jobId); }

  waitTicks(ticks) {
    return new Promise((resolve) => {
      this.waiters.push({ dueTick: this.currentTick + Math.max(1, ticks), resolve });
    });
  }

  /** Runs everything scheduled for the tick. Returns ms spent in script code. */
  tick() {
    this.currentTick++;
    const tick = this.currentTick;
    const started = Date.now();

    for (const [id, task] of [...this.tasks]) {
      if (task.dueTick > tick) continue;
      if (task.kind === 'interval') task.dueTick = tick + task.interval;
      else this.tasks.delete(id);
      this._invoke(task, id);
    }

    // Jobs get a slice of the tick, like Bedrock's cooperative job system.
    const jobBudgetMs = 5;
    for (const [id, gen] of [...this.jobs]) {
      const jobStart = Date.now();
      try {
        while (Date.now() - jobStart < jobBudgetMs) {
          const { done } = gen.next();
          if (done) { this.jobs.delete(id); break; }
        }
      } catch (err) {
        this.jobs.delete(id);
        this.ctx.logger.exception('system.runJob', err, 'job พัง');
        this.ctx.stats.handlerErrors++;
      }
    }

    for (const w of [...this.waiters]) {
      if (w.dueTick <= tick) {
        this.waiters.splice(this.waiters.indexOf(w), 1);
        w.resolve();
      }
    }

    const elapsed = Date.now() - started;
    if (elapsed > 50) {
      this.ctx.logger.warn('watchdog', `tick ${tick} ใช้เวลา ${elapsed}ms (เกิน 50ms = ต่ำกว่า 20 TPS)`);
      this.ctx.stats.slowTicks++;
    }
    if (elapsed > 1000) {
      this.ctx.logger.error('watchdog', `tick ${tick} ค้าง ${elapsed}ms — ของจริง Minecraft จะสั่ง watchdogTerminate และปิดสคริปต์`);
      this.ctx.events.system.beforeEvents.watchdogTerminate.emit({ cancel: false, terminateReason: 'Hang' });
    }
    return elapsed;
  }

  _invoke(task, id) {
    try {
      task.callback();
    } catch (err) {
      this.ctx.logger.exception(`system.${task.kind}#${id}`, err, 'callback พัง');
      this.ctx.stats.handlerErrors++;
      if (task.kind === 'interval') {
        this.ctx.logger.warn('system', `runInterval #${id} โยน error — ของจริงจะยิง error ซ้ำทุก ${task.interval} tick`);
      }
    }
  }

  stats() {
    return {
      currentTick: this.currentTick,
      pendingTasks: this.tasks.size,
      intervals: [...this.tasks.values()].filter((t) => t.kind === 'interval').length,
      jobs: this.jobs.size,
    };
  }
}
