import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 15000,
});

api.interceptors.response.use(
  (r) => r.data,
  (err) => Promise.reject(err),
);

export default api;
