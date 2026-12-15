import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            '@': path.resolve(__dirname, './src'),
            '@features': path.resolve(__dirname, './src/features'),
            '@shared': path.resolve(__dirname, './src/shared'),
            '@components': path.resolve(__dirname, './src/shared/components'),
            '@hooks': path.resolve(__dirname, './src/shared/hooks'),
            '@utils': path.resolve(__dirname, './src/shared/utils'),
            '@types': path.resolve(__dirname, './src/shared/types'),
            '@config': path.resolve(__dirname, './src/config'),
            '@app': path.resolve(__dirname, './src/app'),
        },
    },
    server: {
        port: 5173,
        host: true,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
                rewrite: function (path) { return path.replace(/^\/api/, '/api/v1'); },
            },
            '/ws': {
                target: 'ws://localhost:8000',
                ws: true,
            },
        },
    },
    build: {
        outDir: 'dist',
        sourcemap: true,
        rollupOptions: {
            output: {
                manualChunks: {
                    vendor: ['react', 'react-dom', 'react-router-dom'],
                    query: ['@tanstack/react-query'],
                    ui: ['@radix-ui/react-dialog', '@radix-ui/react-dropdown-menu', '@radix-ui/react-select'],
                    charts: ['recharts'],
                    forms: ['react-hook-form', '@hookform/resolvers', 'zod'],
                    utils: ['date-fns', 'date-fns-tz', 'clsx', 'tailwind-merge'],
                    pdf: ['jspdf', 'jspdf-autotable'],
                    excel: ['xlsx', 'file-saver'],
                },
            },
        },
        chunkSizeWarningLimit: 1000,
    },
    optimizeDeps: {
        include: ['react', 'react-dom', 'react-router-dom'],
    },
    define: {
        'import.meta.env.VITE_APP_VERSION': JSON.stringify(process.env.npm_package_version),
    },
});
