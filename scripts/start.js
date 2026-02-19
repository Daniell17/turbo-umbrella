const { spawnSync } = require('child_process');
const path = require('path');

const arg = process.argv[2];
const rootDir = path.join(__dirname, '..');

if (arg === 'python') {
  const result = spawnSync('yarn', ['start:python'], { stdio: 'inherit', cwd: rootDir });
  process.exit(result.status ?? 1);
} else if (arg === 'nestjs') {
  const result = spawnSync('npm', ['run', 'start:dev', '--prefix', 'apps/api-gateway/nestjs'], {
    stdio: 'inherit',
    cwd: rootDir,
    shell: true
  });
  process.exit(result.status ?? 1);
} else {
  console.log('Usage: yarn start python | yarn start nestjs');
  process.exit(1);
}
