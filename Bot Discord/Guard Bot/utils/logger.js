// utils/logger.js
// Writes the log to the console and to a daily file in logs/ (secrets are hidden first). Always English.
const fs = require('fs');
const path = require('path');

const LOG_DIR = path.join(__dirname, '..', 'logs');
let secrets = [];

function setSecrets(values) {
  secrets = values.filter((value) => typeof value === 'string' && value.length >= 6);
}

function redact(text) {
  let output = String(text);
  for (const secret of secrets) {
    output = output.split(secret).join('[REDACTED]');
  }
  return output;
}

function logAction(message, level = 'INFO') {
  const now = new Date();
  const day = now.toLocaleDateString('sv-SE');
  const line = `[${now.toLocaleString('sv-SE')}] [${level}] ${redact(message)}`;

  if (level === 'ERROR') console.error(line);
  else console.log(line);

  try {
    fs.mkdirSync(LOG_DIR, { recursive: true });
    fs.appendFileSync(path.join(LOG_DIR, `${day}.log`), `${line}\n`, 'utf8');
  } catch (err) {
    console.error(`Could not write the log file: ${err.message}`);
  }
}

module.exports = { logAction, setSecrets, redact };
