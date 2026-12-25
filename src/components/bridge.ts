import { ModelRef, ref, watch } from "vue";

export type BridgeData = {[key: string]: any};
export type BridgeStatus = {[key: string]: 'idle' | 'reading' | 'writing'};

export function makeBridge(bridgeData: ModelRef<BridgeData>, bridgeStatus: ModelRef<BridgeStatus>, props: any) {
  function bridge<T>(
    name: string, defaultValue: T,
    getPy: string, getLocals: () => object,
    setPy: string, setLocals: (value: Exclude<T, undefined>) => object,
    options?: { immediateWrite?: boolean; reloadOnFalse?: boolean }
  ) {
    let modelRef;
    if (name) {
      bridgeData.value[name] ??= defaultValue;
      modelRef = ref<T>(bridgeData.value[name]); // necessary as bridgeData of Array doesn't update when assigned with index
    } else {
      modelRef = ref<T>();
    }
    let readVersion = 0;
    let noWriteOnce = false;
    let noUpdateOnce = false;
    // the following watch is for updating self value when outer (upstream) value changes
    if (name) {
      watch(() => bridgeData.value[name], (value) => {
        if (noUpdateOnce) { noUpdateOnce = false; return; }
        modelRef.value = value;
      }, {deep: true});
    }
    // read is for fetching downstream value from the hardware
    const read = () => {
      if (props.hard) {
        if (name) { bridgeStatus.value[name] = 'reading'; }
        const version = ++readVersion;
        props.py(getPy.replace('%p', 'profile=pt.Profile[profile]'), {
          locals: {profile: props.activeProfile.toUpperCase(), ...getLocals()}
        }).then((r: any) => {
          if (version !== readVersion) return;
          if (modelRef.value !== r) {
            noWriteOnce = true;
            modelRef.value = r;
          }
        }).finally(() => {
          if (name) { bridgeStatus.value[name] = 'idle'; }
        });
      }
    };
    read();
    // if active profile changes, read
    watch(() => [props.activeProfile, getLocals()], read, {deep: true});
    let lastWrite: number | null = null;
    // when self value changes, propagate to upstream and downstream
    watch(modelRef, (value) => {
      noUpdateOnce = true;
      if (name) { bridgeData.value[name] = value; } // sync outer value
      if (noWriteOnce) { noWriteOnce = false; return; }
      if (!props.hard || value === undefined) { return; }
      const version = ++readVersion;
      const locals = {profile: props.activeProfile.toUpperCase(), ...setLocals(JSON.parse(JSON.stringify(value)) as Exclude<T, undefined>)};
      if (lastWrite) { clearTimeout(lastWrite); }
      if (name) { bridgeStatus.value[name] = 'writing'; }
      const write = () => {
        lastWrite = null;
        props.py(setPy.replace('%p', 'profile=pt.Profile[profile]'), {
          locals
        }).then((result: unknown) => {
          if (options?.reloadOnFalse && version === readVersion && result === false) read();
        }).finally(() => {
          if (version !== readVersion) return;
          if (name) { bridgeStatus.value[name] = 'idle'; }
        });
      };
      if (options?.immediateWrite) write();
      else lastWrite = setTimeout(write, 500);
    }, {deep: true});
    return modelRef;
  }

  return bridge;
}