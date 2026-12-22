import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const api = process.env.API_URL ?? "http://127.0.0.1:8000";
// 배포(vercel.json)와 같은 주소를 백엔드로 보낸다. changeOrigin을 끄면 백엔드가 만드는 링크도 이 주소가 된다.
const proxy = Object.fromEntries(
  ["/api", "/mcp", "/llms.txt", "/record-demo.md", "/docs", "/openapi.json", "^/posts/\\d+\\.md$"].map((p) => [
    p,
    { target: api, changeOrigin: false },
  ]),
);

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy },
  preview: { port: 4173, proxy },
});
