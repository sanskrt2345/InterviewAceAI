import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Port must stay 5173 because the backend's CORS setting allows only that.
export default defineConfig({ plugins: [react()], server: { port: 5173, strictPort: true } });
