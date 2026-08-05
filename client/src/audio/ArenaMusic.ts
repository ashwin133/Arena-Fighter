const BPM = 92;
const STEPS_PER_BAR = 16;
const STEP_SECONDS = 60 / BPM / 4;
const SCHEDULE_AHEAD_SECONDS = 0.35;
const SCHEDULER_INTERVAL_MS = 75;

export type MusicScene = "welcome" | "lobby" | "match";

interface SceneMix {
  ambient: number;
  rhythm: number;
  lead: number;
}

interface Harmony {
  pad: readonly number[];
  bass: number;
  arpeggio: readonly number[];
}

const SCENE_MIX: Record<MusicScene, SceneMix> = {
  welcome: { ambient: 0.96, rhythm: 0.14, lead: 0.3 },
  lobby: { ambient: 0.84, rhythm: 0.56, lead: 0.5 },
  match: { ambient: 0.76, rhythm: 0.94, lead: 0.76 },
};

const PROGRESSION: readonly Harmony[] = [
  { pad: [50, 57, 60, 64], bass: 38, arpeggio: [62, 65, 69, 72, 76] },
  { pad: [46, 53, 57, 60], bass: 34, arpeggio: [58, 62, 65, 69, 72] },
  { pad: [45, 53, 57, 64], bass: 33, arpeggio: [57, 60, 65, 69, 76] },
  { pad: [48, 55, 62, 64], bass: 36, arpeggio: [60, 62, 64, 67, 72] },
  { pad: [43, 50, 53, 57], bass: 31, arpeggio: [55, 58, 62, 65, 69] },
  { pad: [46, 53, 57, 62], bass: 34, arpeggio: [58, 62, 65, 69, 74] },
  { pad: [45, 50, 57, 60], bass: 33, arpeggio: [57, 62, 65, 69, 72] },
  { pad: [48, 55, 57, 62], bass: 36, arpeggio: [60, 62, 64, 67, 69] },
];

const ARPEGGIO_ORDER = [0, 2, 1, 3, 2, 4, 3, 1] as const;

const LEAD_PHRASE: readonly (readonly (number | null)[])[] = [
  [null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null, null, null, 69, null, null, null, 72, null],
  [74, null, null, null, 69, null, null, 72, null, null, 76, null, 74, null, null, null],
  [77, null, null, 76, null, null, 72, null, 69, null, null, null, 72, null, null, null],
  [null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null, null, null, 65, null, null, null, 69, null],
  [69, null, null, 72, null, 74, null, null, 76, null, null, 74, null, null, 72, null],
  [77, null, 76, null, null, 74, null, null, 72, null, 69, null, null, null, 72, null],
];

function midiFrequency(note: number): number {
  return 440 * 2 ** ((note - 69) / 12);
}

function silenceAt(param: AudioParam, time: number): void {
  param.setValueAtTime(0.0001, time);
}

export interface MusicEngine {
  start(): Promise<void>;
  stop(): Promise<void>;
  suspend(): Promise<void>;
  resume(): Promise<void>;
  setScene(scene: MusicScene): void;
  dispose(): void;
}

export class ArenaMusic implements MusicEngine {
  private context: AudioContext | null = null;
  private ambientBus: GainNode | null = null;
  private rhythmBus: GainNode | null = null;
  private leadBus: GainNode | null = null;
  private master: GainNode | null = null;
  private noise: AudioBuffer | null = null;
  private scheduler: number | null = null;
  private nextStepAt = 0;
  private stepIndex = 0;
  private scene: MusicScene = "welcome";

  async start(): Promise<void> {
    if (this.context) {
      await this.resume();
      return;
    }

    const context = new AudioContext({ latencyHint: "playback" });
    this.context = context;
    this.noise = this.buildNoiseBuffer(context);
    this.buildSignalPath(context);
    await context.resume();

    this.nextStepAt = context.currentTime + 0.08;
    this.stepIndex = 0;
    this.scheduleAhead();
    this.scheduler = window.setInterval(
      () => this.scheduleAhead(),
      SCHEDULER_INTERVAL_MS,
    );

    const master = this.master;
    if (master) {
      master.gain.cancelScheduledValues(context.currentTime);
      master.gain.setValueAtTime(0.0001, context.currentTime);
      master.gain.exponentialRampToValueAtTime(0.46, context.currentTime + 1.8);
    }
  }

  async stop(): Promise<void> {
    const context = this.context;
    if (!context) return;
    this.clearScheduler();

    if (this.master && context.state !== "closed") {
      const now = context.currentTime;
      this.master.gain.cancelScheduledValues(now);
      this.master.gain.setValueAtTime(Math.max(this.master.gain.value, 0.0001), now);
      this.master.gain.exponentialRampToValueAtTime(0.0001, now + 0.24);
      await new Promise<void>((resolve) => window.setTimeout(resolve, 270));
    }

    if (context.state !== "closed") await context.close();
    if (this.context === context) this.resetNodes();
  }

  async suspend(): Promise<void> {
    const context = this.context;
    if (context?.state === "running") await context.suspend();
  }

  async resume(): Promise<void> {
    const context = this.context;
    if (context?.state === "suspended") await context.resume();
  }

  setScene(scene: MusicScene): void {
    this.scene = scene;
    const context = this.context;
    if (!context || context.state === "closed") return;
    this.applySceneMix(context, 1.4);
  }

  dispose(): void {
    const context = this.context;
    this.clearScheduler();
    this.resetNodes();
    if (context && context.state !== "closed") {
      void context.close().catch(() => undefined);
    }
  }

  private buildSignalPath(context: AudioContext): void {
    const ambientBus = context.createGain();
    const rhythmBus = context.createGain();
    const leadBus = context.createGain();
    const mix = context.createGain();
    mix.gain.value = 0.82;

    const tone = context.createBiquadFilter();
    tone.type = "lowpass";
    tone.frequency.value = 6100;
    tone.Q.value = 0.3;

    const compressor = context.createDynamicsCompressor();
    compressor.threshold.value = -20;
    compressor.knee.value = 20;
    compressor.ratio.value = 3.4;
    compressor.attack.value = 0.018;
    compressor.release.value = 0.38;

    const delay = context.createDelay(1);
    delay.delayTime.value = STEP_SECONDS * 3;
    const delayFeedback = context.createGain();
    delayFeedback.gain.value = 0.22;
    const delayReturn = context.createGain();
    delayReturn.gain.value = 0.15;

    const reverb = context.createConvolver();
    reverb.buffer = this.buildReverbImpulse(context);
    const reverbReturn = context.createGain();
    reverbReturn.gain.value = 0.17;

    const master = context.createGain();
    master.gain.value = 0.0001;

    ambientBus.connect(mix);
    rhythmBus.connect(mix);
    leadBus.connect(mix);
    ambientBus.connect(reverb);
    leadBus.connect(reverb);
    reverb.connect(reverbReturn);
    reverbReturn.connect(mix);
    leadBus.connect(delay);
    delay.connect(delayFeedback);
    delayFeedback.connect(delay);
    delay.connect(delayReturn);
    delayReturn.connect(mix);
    mix.connect(tone);
    tone.connect(compressor);
    compressor.connect(master);
    master.connect(context.destination);

    this.ambientBus = ambientBus;
    this.rhythmBus = rhythmBus;
    this.leadBus = leadBus;
    this.master = master;
    this.applySceneMix(context, 0);
  }

  private applySceneMix(context: AudioContext, transitionSeconds: number): void {
    const levels = SCENE_MIX[this.scene];
    this.rampBus(this.ambientBus, levels.ambient, context, transitionSeconds);
    this.rampBus(this.rhythmBus, levels.rhythm, context, transitionSeconds);
    this.rampBus(this.leadBus, levels.lead, context, transitionSeconds);
  }

  private rampBus(
    bus: GainNode | null,
    target: number,
    context: AudioContext,
    transitionSeconds: number,
  ): void {
    if (!bus) return;
    const now = context.currentTime;
    bus.gain.cancelScheduledValues(now);
    if (transitionSeconds === 0) {
      bus.gain.setValueAtTime(target, now);
      return;
    }
    bus.gain.setValueAtTime(Math.max(bus.gain.value, 0.0001), now);
    bus.gain.linearRampToValueAtTime(target, now + transitionSeconds);
  }

  private buildNoiseBuffer(context: AudioContext): AudioBuffer {
    const length = Math.floor(context.sampleRate * 0.75);
    const buffer = context.createBuffer(1, length, context.sampleRate);
    const samples = buffer.getChannelData(0);
    for (let index = 0; index < samples.length; index += 1) {
      samples[index] = Math.random() * 2 - 1;
    }
    return buffer;
  }

  private buildReverbImpulse(context: AudioContext): AudioBuffer {
    const length = Math.floor(context.sampleRate * 2.25);
    const impulse = context.createBuffer(2, length, context.sampleRate);
    for (let channel = 0; channel < impulse.numberOfChannels; channel += 1) {
      const samples = impulse.getChannelData(channel);
      for (let index = 0; index < samples.length; index += 1) {
        const envelope = (1 - index / samples.length) ** 2.7;
        samples[index] = (Math.random() * 2 - 1) * envelope;
      }
    }
    return impulse;
  }

  private scheduleAhead(): void {
    const context = this.context;
    if (!context || context.state === "closed") return;
    if (this.nextStepAt < context.currentTime - STEP_SECONDS) {
      this.nextStepAt = context.currentTime + 0.04;
    }

    const horizon = context.currentTime + SCHEDULE_AHEAD_SECONDS;
    while (this.nextStepAt < horizon) {
      this.scheduleStep(this.stepIndex, this.nextStepAt);
      this.nextStepAt += STEP_SECONDS;
      this.stepIndex += 1;
    }
  }

  private scheduleStep(stepIndex: number, time: number): void {
    const barStep = stepIndex % STEPS_PER_BAR;
    const barIndex = Math.floor(stepIndex / STEPS_PER_BAR);
    const harmonyIndex = barIndex % PROGRESSION.length;
    const harmony = PROGRESSION[harmonyIndex];

    if (barStep === 0) {
      this.schedulePad(harmony.pad, time);
      this.scheduleBass(harmony.bass, time, STEP_SECONDS * 3.6, 1);
    }
    if (barStep === 6) this.scheduleBass(harmony.bass + 7, time, STEP_SECONDS * 1.7, 0.76);
    if (barStep === 8) this.scheduleBass(harmony.bass + 12, time, STEP_SECONDS * 2.8, 0.88);
    if (barStep === 11 && barIndex % 2 === 1) {
      this.scheduleBass(harmony.bass + 7, time, STEP_SECONDS * 1.6, 0.62);
    }
    if (barStep === 14) {
      const nextHarmony = PROGRESSION[(harmonyIndex + 1) % PROGRESSION.length];
      this.scheduleBass(nextHarmony.bass + 12, time, STEP_SECONDS * 1.5, 0.68);
    }

    if (barStep % 2 === 0) {
      const arpPosition = barStep / 2;
      const noteIndex = ARPEGGIO_ORDER[(arpPosition + harmonyIndex) % ARPEGGIO_ORDER.length];
      this.schedulePluck(harmony.arpeggio[noteIndex], time, arpPosition % 2 === 0 ? 1 : 0.72);
      this.scheduleHat(time, barStep % 4 === 2 ? 1 : 0.62, barStep === 14 && barIndex % 2 === 1);
    }

    if (barStep === 0 || barStep === 8 || (barStep === 10 && barIndex % 2 === 1)) {
      this.scheduleKick(time, barStep === 0 ? 1 : 0.78);
    }
    if (barStep === 4 || barStep === 12) this.scheduleSnare(time, barStep === 12 ? 1 : 0.86);
    if (barStep === 15 && barIndex % 4 === 3) this.scheduleSnare(time, 0.24);

    const leadNote = LEAD_PHRASE[harmonyIndex][barStep];
    if (leadNote !== null) this.scheduleLead(leadNote, time);
    if (barStep === 7 || barStep === 15) this.scheduleTexture(time, barStep === 15 ? 1 : 0.65);
    if (barStep === 12 && harmonyIndex === PROGRESSION.length - 1) this.scheduleRiser(time);
  }

  private schedulePad(notes: readonly number[], time: number): void {
    const context = this.context;
    const bus = this.ambientBus;
    if (!context || !bus) return;
    const duration = STEP_SECONDS * 18;
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    filter.type = "lowpass";
    filter.Q.value = 0.55;
    filter.frequency.setValueAtTime(620, time);
    filter.frequency.exponentialRampToValueAtTime(1850, time + duration * 0.58);
    filter.frequency.exponentialRampToValueAtTime(820, time + duration);
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.016, time + 0.72);
    gain.gain.setValueAtTime(0.013, time + duration - 0.72);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    filter.connect(gain);
    gain.connect(bus);

    notes.forEach((note, index) => {
      const oscillator = context.createOscillator();
      oscillator.type = index === 0 ? "sawtooth" : "triangle";
      oscillator.frequency.value = midiFrequency(note);
      oscillator.detune.value = [-6, 3, -3, 6][index] ?? 0;
      oscillator.connect(filter);
      oscillator.start(time);
      oscillator.stop(time + duration + 0.05);
    });
  }

  private scheduleBass(
    note: number,
    time: number,
    duration: number,
    accent: number,
  ): void {
    const context = this.context;
    const bus = this.rhythmBus;
    if (!context || !bus) return;
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    filter.type = "lowpass";
    filter.frequency.value = 340;
    filter.Q.value = 0.7;
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.038 * accent, time + 0.025);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    filter.connect(gain);
    gain.connect(bus);

    (["sine", "triangle"] as const).forEach((type, index) => {
      const oscillator = context.createOscillator();
      oscillator.type = type;
      oscillator.frequency.value = midiFrequency(note + index * 12);
      oscillator.detune.value = index === 0 ? -2 : 3;
      oscillator.connect(filter);
      oscillator.start(time);
      oscillator.stop(time + duration + 0.04);
    });
  }

  private schedulePluck(note: number, time: number, accent: number): void {
    const context = this.context;
    const bus = this.leadBus;
    if (!context || !bus) return;
    const oscillator = context.createOscillator();
    const shimmer = context.createOscillator();
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    oscillator.type = "triangle";
    oscillator.frequency.value = midiFrequency(note);
    shimmer.type = "sine";
    shimmer.frequency.value = midiFrequency(note + 12);
    shimmer.detune.value = 5;
    filter.type = "lowpass";
    filter.Q.value = 1.2;
    filter.frequency.setValueAtTime(2600, time);
    filter.frequency.exponentialRampToValueAtTime(740, time + 0.58);
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.015 * accent, time + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + 0.62);
    oscillator.connect(filter);
    shimmer.connect(filter);
    filter.connect(gain);
    gain.connect(bus);
    oscillator.start(time);
    shimmer.start(time);
    oscillator.stop(time + 0.66);
    shimmer.stop(time + 0.66);
  }

  private scheduleLead(note: number, time: number): void {
    const context = this.context;
    const bus = this.leadBus;
    if (!context || !bus) return;
    const oscillator = context.createOscillator();
    const body = context.createOscillator();
    const vibrato = context.createOscillator();
    const vibratoDepth = context.createGain();
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    const duration = STEP_SECONDS * 2.7;
    oscillator.type = "triangle";
    oscillator.frequency.value = midiFrequency(note);
    body.type = "sine";
    body.frequency.value = midiFrequency(note - 12);
    vibrato.frequency.value = 5.1;
    vibratoDepth.gain.value = 7;
    vibrato.connect(vibratoDepth);
    vibratoDepth.connect(oscillator.detune);
    filter.type = "lowpass";
    filter.Q.value = 0.8;
    filter.frequency.setValueAtTime(1800, time);
    filter.frequency.exponentialRampToValueAtTime(3100, time + duration * 0.4);
    filter.frequency.exponentialRampToValueAtTime(1100, time + duration);
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.019, time + 0.065);
    gain.gain.setValueAtTime(0.015, time + duration * 0.58);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    oscillator.connect(filter);
    body.connect(filter);
    filter.connect(gain);
    gain.connect(bus);
    oscillator.start(time);
    body.start(time);
    vibrato.start(time);
    oscillator.stop(time + duration + 0.04);
    body.stop(time + duration + 0.04);
    vibrato.stop(time + duration + 0.04);
  }

  private scheduleKick(time: number, accent: number): void {
    const context = this.context;
    const bus = this.rhythmBus;
    if (!context || !bus) return;
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.type = "sine";
    oscillator.frequency.setValueAtTime(142, time);
    oscillator.frequency.exponentialRampToValueAtTime(45, time + 0.22);
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.078 * accent, time + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + 0.34);
    oscillator.connect(gain);
    gain.connect(bus);
    oscillator.start(time);
    oscillator.stop(time + 0.36);
  }

  private scheduleSnare(time: number, accent: number): void {
    const context = this.context;
    const bus = this.rhythmBus;
    const noise = this.noise;
    if (!context || !bus || !noise) return;
    const source = context.createBufferSource();
    const noiseFilter = context.createBiquadFilter();
    const noiseGain = context.createGain();
    source.buffer = noise;
    noiseFilter.type = "bandpass";
    noiseFilter.frequency.value = 1900;
    noiseFilter.Q.value = 0.75;
    silenceAt(noiseGain.gain, time);
    noiseGain.gain.linearRampToValueAtTime(0.024 * accent, time + 0.008);
    noiseGain.gain.exponentialRampToValueAtTime(0.0001, time + 0.19);
    source.connect(noiseFilter);
    noiseFilter.connect(noiseGain);
    noiseGain.connect(bus);

    const body = context.createOscillator();
    const bodyGain = context.createGain();
    body.type = "triangle";
    body.frequency.setValueAtTime(185, time);
    body.frequency.exponentialRampToValueAtTime(118, time + 0.12);
    silenceAt(bodyGain.gain, time);
    bodyGain.gain.linearRampToValueAtTime(0.018 * accent, time + 0.006);
    bodyGain.gain.exponentialRampToValueAtTime(0.0001, time + 0.14);
    body.connect(bodyGain);
    bodyGain.connect(bus);
    source.start(time);
    source.stop(time + 0.2);
    body.start(time);
    body.stop(time + 0.16);
  }

  private scheduleHat(time: number, accent: number, open: boolean): void {
    const context = this.context;
    const bus = this.rhythmBus;
    const noise = this.noise;
    if (!context || !bus || !noise) return;
    const source = context.createBufferSource();
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    const duration = open ? 0.2 : 0.055;
    source.buffer = noise;
    filter.type = "highpass";
    filter.frequency.value = open ? 5700 : 6800;
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.008 * accent, time + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    source.connect(filter);
    filter.connect(gain);
    gain.connect(bus);
    source.start(time);
    source.stop(time + duration + 0.01);
  }

  private scheduleTexture(time: number, accent: number): void {
    const context = this.context;
    const bus = this.ambientBus;
    const noise = this.noise;
    if (!context || !bus || !noise) return;
    const source = context.createBufferSource();
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    source.buffer = noise;
    filter.type = "bandpass";
    filter.frequency.value = 3200;
    filter.Q.value = 2.4;
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.0035 * accent, time + 0.018);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + 0.24);
    source.connect(filter);
    filter.connect(gain);
    gain.connect(bus);
    source.start(time);
    source.stop(time + 0.25);
  }

  private scheduleRiser(time: number): void {
    const context = this.context;
    const bus = this.ambientBus;
    const noise = this.noise;
    if (!context || !bus || !noise) return;
    const source = context.createBufferSource();
    const filter = context.createBiquadFilter();
    const gain = context.createGain();
    const duration = STEP_SECONDS * 4;
    source.buffer = noise;
    source.loop = true;
    filter.type = "bandpass";
    filter.Q.value = 1.6;
    filter.frequency.setValueAtTime(480, time);
    filter.frequency.exponentialRampToValueAtTime(5200, time + duration);
    silenceAt(gain.gain, time);
    gain.gain.linearRampToValueAtTime(0.009, time + duration * 0.72);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    source.connect(filter);
    filter.connect(gain);
    gain.connect(bus);
    source.start(time);
    source.stop(time + duration + 0.01);
  }

  private clearScheduler(): void {
    if (this.scheduler !== null) {
      window.clearInterval(this.scheduler);
      this.scheduler = null;
    }
  }

  private resetNodes(): void {
    this.context = null;
    this.ambientBus = null;
    this.rhythmBus = null;
    this.leadBus = null;
    this.master = null;
    this.noise = null;
    this.nextStepAt = 0;
    this.stepIndex = 0;
  }
}
