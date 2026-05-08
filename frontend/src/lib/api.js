import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const client = axios.create({ baseURL: API, timeout: 60000 });

export const fetchHeatmap = (index) => client.get(`/heatmap/${index}`).then((r) => r.data);
export const fetchSentiment = () => client.get(`/market/sentiment`).then((r) => r.data);
export const fetchNews = (limit = 20) => client.get(`/news`, { params: { limit } }).then((r) => r.data);
export const fetchAlerts = () => client.get(`/alerts/meme-pump`).then((r) => r.data);
export const fetchRecommendations = (params = {}) =>
  client.get(`/recommendations`, { params }).then((r) => r.data);
export const fetchHistory = (limit = 30) =>
  client.get(`/recommendations/history`, { params: { limit } }).then((r) => r.data);
export const fetchStockDetail = (ticker) => client.get(`/stock/${ticker}`).then((r) => r.data);
export const analyzeStock = (ticker, language = "ar") =>
  client.post(`/stock/analyze`, { ticker, language }).then((r) => r.data);
export const sendTelegram = (ticker, index, language = "ar") =>
  client.post(`/telegram/send`, { ticker, index, language }).then((r) => r.data);

export default client;
