// Vercel Function: delegates to the compiled Nest app (built by `npm run vercel-build`).
module.exports = require('../dist/src/serverless').default;
