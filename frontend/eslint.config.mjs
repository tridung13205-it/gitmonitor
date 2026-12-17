import { defineConfig, globalIgnores } from 'eslint/config'
import nextVitals from 'eslint-config-next/core-web-vitals'
import nextTs from 'eslint-config-next/typescript'

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores(['.next/**', 'out/**', 'build/**', 'next-env.d.ts']),
  // Mã hiện có chạy React 18; các rule mới của eslint-config-next 16 cần
  // refactor riêng để tránh thay đổi nghiệp vụ trong lần vá dependency.
  {
    files: [
      'app/dashboard/**/page.tsx',
      'app/dashboard/page.tsx',
      'app/groups/page.tsx',
      'app/repositories/page.tsx',
      'components/GraphVisualization.tsx',
      'context/AuthContext.tsx',
    ],
    rules: {
      'react-hooks/set-state-in-effect': 'off',
    },
  },
  {
    files: ['app/dashboard/**/*.tsx'],
    rules: {
      'react-hooks/purity': 'off',
    },
  },
  {
    files: ['app/groups/page.tsx', 'app/login/page.tsx'],
    rules: {
      '@typescript-eslint/no-explicit-any': 'off',
    },
  },
])
