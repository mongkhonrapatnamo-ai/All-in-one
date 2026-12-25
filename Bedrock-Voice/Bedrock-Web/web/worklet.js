// Audio worklets for the voice page.
//   vz-capture: cuts the microphone into 20 ms frames and sends them (with their loudness) to the page.
//   vz-player:  plays one player's voice from small chunks, with a short buffer that absorbs network jitter.

class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.size = Math.round(sampleRate * 0.02);
    this.frame = new Float32Array(this.size);
    this.at = 0;
  }

  process(inputs) {
    const input = inputs[0]?.[0];
    if (!input) return true;
    let i = 0;
    while (i < input.length) {
      const n = Math.min(input.length - i, this.size - this.at);
      this.frame.set(input.subarray(i, i + n), this.at);
      this.at += n;
      i += n;
      if (this.at === this.size) {
        let sum = 0;
        for (let k = 0; k < this.size; k++) sum += this.frame[k] * this.frame[k];
        const frame = this.frame;
        this.port.postMessage({ frame, rms: Math.sqrt(sum / this.size) }, [frame.buffer]);
        this.frame = new Float32Array(this.size);
        this.at = 0;
      }
    }
    return true;
  }
}

class Player extends AudioWorkletProcessor {
  constructor() {
    super();
    this.queue = [];
    this.offset = 0;
    this.buffered = 0;
    this.playing = false;
    this.start = Math.round(sampleRate * 0.06); // wait for 60 ms before playing (and again after running dry)
    this.most = Math.round(sampleRate * 0.25); // more than 250 ms waiting: drop the oldest, so the voice stays live
    this.port.onmessage = ({ data }) => {
      this.queue.push(data);
      this.buffered += data.length;
      while (this.buffered > this.most && this.queue.length > 1) {
        const old = this.queue.shift();
        this.buffered -= old.length - this.offset;
        this.offset = 0;
      }
    };
  }

  process(_inputs, outputs) {
    const out = outputs[0][0];
    if (!this.playing) {
      if (this.buffered < this.start) {
        out.fill(0);
        return true;
      }
      this.playing = true;
    }
    let i = 0;
    while (i < out.length) {
      const head = this.queue[0];
      if (!head) {
        out.fill(0, i);
        this.playing = false;
        break;
      }
      const n = Math.min(out.length - i, head.length - this.offset);
      out.set(head.subarray(this.offset, this.offset + n), i);
      i += n;
      this.offset += n;
      this.buffered -= n;
      if (this.offset >= head.length) {
        this.queue.shift();
        this.offset = 0;
      }
    }
    return true;
  }
}

registerProcessor('vz-capture', Capture);
registerProcessor('vz-player', Player);
