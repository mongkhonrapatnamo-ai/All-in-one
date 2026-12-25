// This computer's Tailscale name and an https certificate for it (Let's Encrypt, through Tailscale), so friends on
// Tailscale can open the voice page over https. Needs "HTTPS Certificates" switched on once in the Tailscale admin
// console (DNS page). The certificate is kept in data\ and renewed by Tailscale when it gets old.
import { execFile } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const EXE = process.platform === 'win32' ? path.join(process.env.ProgramFiles ?? 'C:\\Program Files', 'Tailscale', 'tailscale.exe') : 'tailscale';

const run = (args, timeout = 30000) =>
  new Promise((resolve, reject) => {
    execFile(EXE, args, { timeout, windowsHide: true, maxBuffer: 8 * 1024 * 1024 }, (error, stdout, stderr) => {
      if (error) reject(new Error(String(stderr || error.message).trim().split(/\r?\n/)[0]));
      else resolve(stdout);
    });
  });

// { name, ip, https: boolean (certificates allowed in the tailnet) } or null when Tailscale isn't running here.
export async function tailscaleInfo() {
  if (process.platform === 'win32' && !fs.existsSync(EXE)) return null;
  try {
    const status = JSON.parse(await run(['status', '--json']));
    const name = String(status.Self?.DNSName ?? '').replace(/\.$/, '');
    const ip = (status.Self?.TailscaleIPs ?? []).find((a) => a.includes('.')) ?? null;
    if (!name) return null;
    return { name, ip, https: (status.CertDomains ?? []).length > 0, online: status.BackendState === 'Running' };
  } catch {
    return null;
  }
}

// Gets (or renews) the certificate. Resolves { key, cert } or throws with a reason.
export async function tailscaleCert(name, dataDir) {
  fs.mkdirSync(dataDir, { recursive: true });
  const certFile = path.join(dataDir, 'tailscale.crt');
  const keyFile = path.join(dataDir, 'tailscale.key');
  try {
    await run(['cert', '--cert-file', certFile, '--key-file', keyFile, name], 120000);
  } catch (e) {
    if (!fs.existsSync(certFile)) throw e; // keep using the last one if renewing failed
  }
  return { key: fs.readFileSync(keyFile), cert: fs.readFileSync(certFile) };
}
