import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
})

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('api_token') || 'video-heat-default-token'
  config.headers['X-API-Token'] = token
  return config
})

export default client
