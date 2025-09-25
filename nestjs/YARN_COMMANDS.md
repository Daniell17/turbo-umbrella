# Yarn Commands Reference

This project now uses Yarn instead of npm for package management. Here are the most commonly used commands:

## Package Management
```bash
# Install all dependencies
yarn install

# Add a new dependency
yarn add package-name

# Add a development dependency
yarn add -D package-name

# Remove a dependency
yarn remove package-name

# Update dependencies
yarn upgrade
```

## Scripts
```bash
# Development
yarn start:dev

# Build
yarn build

# Production
yarn start:prod

# Testing
yarn test
yarn test:watch
yarn test:cov
yarn test:e2e

# Linting
yarn lint

# Formatting
yarn format
```

## Benefits of Yarn
- **Faster installs**: Yarn caches packages and parallelizes downloads
- **Deterministic builds**: yarn.lock ensures consistent installs across environments
- **Better security**: Built-in integrity checking
- **Offline mode**: Can install from cache when offline
- **Workspaces**: Better monorepo support

## Migration Notes
- `package-lock.json` has been removed
- `yarn.lock` is now the lock file
- Dockerfile updated to use yarn
- README.md updated with yarn commands
