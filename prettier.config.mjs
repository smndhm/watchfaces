import config from '@dume/dev-config/lint/prettier';

export default {
  ...config,
  overrides: [
    {
      // Bundled by the Pebble SDK's webpack, which reads no trailing comma in a function call (ES2017)
      files: '*/pebble/src/pkjs/**',
      options: { trailingComma: 'es5' },
    },
  ],
};
