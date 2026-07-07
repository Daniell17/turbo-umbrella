const { spawn } = require('child_process');
const path = require('path');

const rootDir = path.join(__dirname, '..');

function run(label, command, args, cwd = rootDir) {
  const child = spawn(command, args, {
    cwd,
    stdio: 'inherit',
    shell: true,
  });
  child.on('exit', (code) => {
    if (code && code !== 0) {
      console.error(`[${label}] exited with code ${code}`);
    }
  });
  return child;
}

console.log('Starting ML core (port 8000) and Nest API gateway (PORT from .env, default 3001)...');
console.log('Frontend (separate terminal): cd football-analysis-frontend && npm run dev  # http://localhost:3000');
console.log('');

const ml = run('ml-core', 'yarn', ['start:python'], rootDir);
const nest = run('nestjs', 'npm', ['run', 'start:dev', '--prefix', 'apps/api-gateway/nestjs'], rootDir);

function shutdown() {
  ml.kill('SIGTERM');
  nest.kill('SIGTERM');
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
