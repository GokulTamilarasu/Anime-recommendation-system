import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

export const getHealth = () => api.get('/health')
export const getGenres = () => api.get('/genres')
export const searchAnime = (q, limit = 10) => api.get('/search', { params: { q, limit } })
export const getSimilar = (anime_id, top_k = 5) => api.post('/similar', { anime_id, top_k })
export const getRecommend = (body) => api.post('/recommend', body) 