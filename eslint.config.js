// The build check from the plan: raw numbers and colours in game code are errors. They belong in data/*.xml.
export default [{ files: ['web/**/*.js'], languageOptions: { sourceType: 'module', ecmaVersion: 2023 }, rules: {
  'no-magic-numbers': ['error', { ignore: [-1, 0, 1, 2] }], 'no-unused-vars': 'error',
  'no-restricted-syntax': ['error', { selector: 'Literal[value=/^(#[0-9a-f]{3,8}|rgba?\\()/i]', message: 'Move this colour to data/ui.xml' }] } }];
