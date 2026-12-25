// pm2 settings for running the shop bot on your own machine (not used by Discloud)
// Start:  pm2 start ecosystem.config.js   then   pm2 save
// See SELF-HOSTING-PM2.md (Thai: โฮสต์เอง-pm2.md) for the whole setup, including starting at Windows boot.
module.exports = {
  apps: [{
    name: 'moonveil-bunny',
    script: 'src/index.js',
    cwd: __dirname,            // .env and data/ are read from this folder
    instances: 1,              // never more than one: two copies with one token answer twice
    exec_mode: 'fork',
    autorestart: true,
    restart_delay: 5000,       // wait 5 s before restarting after a crash
    min_uptime: '30s',         // a run shorter than this counts as a failed start
    max_restarts: 10,          // a wrong/reset token fails fast: stop after 10 failed starts instead of looping
    max_memory_restart: '300M',
    kill_timeout: 10000,       // give the bot time to finish saving before it is stopped
    time: true,                // timestamps in the log files
    out_file: 'logs/out.log',
    error_file: 'logs/error.log',
    merge_logs: true
  }]
};
