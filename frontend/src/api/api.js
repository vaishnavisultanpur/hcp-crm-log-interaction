import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

export const fetchHCPs = () => api.get("/api/hcps").then((r) => r.data);

export const fetchInteractions = (hcpId) =>
  api.get("/api/interactions", { params: hcpId ? { hcp_id: hcpId } : {} }).then((r) => r.data);

export const createInteraction = (payload) =>
  api.post("/api/interactions", payload).then((r) => r.data);

export const updateInteraction = (id, payload) =>
  api.patch(`/api/interactions/${id}`, payload).then((r) => r.data);

export const sendChatMessage = (sessionId, message) =>
  api.post("/api/chat/message", { session_id: sessionId, message }).then((r) => r.data);

export const fetchChatHistory = (sessionId) =>
  api.get(`/api/chat/history/${sessionId}`).then((r) => r.data);

export const seedDemoData = () => api.post("/api/seed").then((r) => r.data);
