import { FlatCompat } from "@eslint/eslintrc";

const compat = new FlatCompat({ baseDirectory: import.meta.dirname });

const eslintConfig = [
  {
    ignores: ["node_modules/**", ".next/**", "out/**", "next-env.d.ts", "test-imports.ts",
      // Tailwind loads this file itself via require(); it must stay CommonJS.
      "tailwind.config.js", "postcss.config.mjs"],
  },
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  {
    rules: {
      // The project passes error objects through api.ts's interceptor;
      // unused vars are prefixed with _ rather than deleted.
      "@typescript-eslint/no-unused-vars": ["warn", { argsIgnorePattern: "^_" }],
    },
  },
];

export default eslintConfig;
