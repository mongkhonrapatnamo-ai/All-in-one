import { buildServer } from './server.js';
import { buildServerUi } from './server-ui.js';
import { SimulatorUnsupportedError } from '../errors.js';

/**
 * Every module specifier the Bedrock script sandbox can resolve.
 * Anything not listed here throws at import time, exactly like on a real device.
 */
export function buildModules(ctx) {
  const modules = new Map();

  modules.set('@minecraft/server', buildServer(ctx));
  modules.set('@minecraft/server-ui', buildServerUi(ctx));

  modules.set('@minecraft/server-net', {
    http: {
      get: notOnMobile('http.get'),
      post: notOnMobile('http.post'),
      request: notOnMobile('http.request'),
      cancelAll: () => {},
    },
    HttpRequest: class {},
    HttpHeader: class {},
    HttpRequestMethod: { Get: 'Get', Head: 'Head', Post: 'Post', Put: 'Put', Delete: 'Delete' },
  });

  modules.set('@minecraft/server-admin', {
    variables: { get: () => undefined, getNames: () => [] },
    secrets: { get: () => undefined, getNames: () => [] },
    ServerSecrets: class {},
    ServerVariables: class {},
  });

  modules.set('@minecraft/server-gametest', {
    register: (suite, name) => {
      ctx.logger.warn('gametest', `register("${suite}","${name}") — GameTest ไม่รันใน MCSim`);
      return { maxTicks: () => ({ structureName: () => ({}) }) };
    },
    registerAsync: () => ({ maxTicks: () => ({ structureName: () => ({}) }) }),
  });

  modules.set('@minecraft/debug-utilities', {
    debugDrawer: { addShape: () => {}, removeAll: () => {} },
    DebugLine: class {}, DebugBox: class {}, DebugSphere: class {}, DebugText: class {},
  });

  modules.set('@minecraft/math', {
    Vector3Utils: buildServer(ctx).Vector3Utils,
    clampNumber: (v, min, max) => Math.max(min, Math.min(max, v)),
  });

  return modules;
}

function notOnMobile(what) {
  return () => {
    throw new SimulatorUnsupportedError(
      `${what}()`,
      '@minecraft/server-net ใช้ได้เฉพาะ Bedrock Dedicated Server ไม่ทำงานบนมือถือ'
    );
  };
}
