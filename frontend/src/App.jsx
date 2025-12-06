import React, { useEffect, useMemo, useState } from 'react'
import { getGenres, searchAnime, getSimilar, getRecommend } from './api/client'
import AnimeCard from './components/AnimeCard'

export default function App() {
  const [genres, setGenres] = useState([])
  const [query, setQuery] = useState('')
  const [genre, setGenre] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [recommendations, setRecommendations] = useState([])
  const [watched, setWatched] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getGenres().then(r => setGenres(r.data)).catch(() => setGenres([]))
  }, [])

  const watchedIds = useMemo(() => watched.map(a => a.anime_id), [watched])

  const onSearch = async () => {
    setError('')
    setLoading(true)
    try {       
      // Ask backend for recommendations based on query/genre and excluding watched
      const body = { query: query || null, genre: genre || null, watched_ids: watchedIds, top_k: 5 }
      const rec = await getRecommend(body)
      setRecommendations(rec.data.recommendations || [])

      // Also show direct search matches for user to pick similar-from
      if (query) {
        const res = await searchAnime(query, 10)
        setSearchResults(res.data || [])
      } else {
        setSearchResults([])
      }
    } catch (e) {
      setError('Failed to search. Ensure backend is running.')
    } finally {
      setLoading(false)
    }
  }

  const onWatched = (anime) => {
    if (!watchedIds.includes(anime.anime_id)) {
      setWatched([anime, ...watched])
    }
  }

  const onSelectSimilar = async (anime) => {
    setError('')
    setLoading(true)
    try {
      const res = await getSimilar(anime.anime_id, 10)
      const filtered = (res.data || []).filter(a => !watchedIds.includes(a.anime_id)).slice(0, 5)
      setRecommendations(filtered)
    } catch (e) {
      setError('Failed to fetch similar anime.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div 
  className="min-h-screen bg-[url('https://images.pexels.com/photos/3075993/pexels-photo-3075993.jpeg')] bg-cover bg-center bg-fixed min-h-screen">
    
    <div className="min-h-screen bg-stone-800/20">
      <div className="max-w-5xl mx-auto p-4">
        <h1 className="text-center text-5xl font-bold text-violet-600">Anime Recommendations</h1>
        

        <div className="mt-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-amber-500">Search by title</label>
            <input
              className="mt-1 w-full rounded border-stone-950 focus:border-pink-600 focus:ring-rose-700"
              placeholder="e.g., Attack on Titan"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-amber-500">Filter by genre</label>
            <select
              className="mt-1 w-full rounded border-stone-950 focus:border-pink-600 focus:ring-rose-700"
              value={genre}
              onChange={(e) => setGenre(e.target.value)}
            >
              <option value="">All</option>
              {genres.map(g => (
                <option key={g} value={g}>{g}</option>
              ))}
            </select>
          </div>
          <div>
            <button
              className="w-full bg-teal-300 border-yellow-500 text-white rounded px-4 py-2 hover:bg-emerald-400"
              onClick={onSearch}
              disabled={loading}
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
        </div>

        {error ? (
          <div className="mt-4 text-sm text-red-500">{error}</div>
        ) : null}

        <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="md:col-span-2">
            <h2 className="text-lg font-semibold text-green-500">Top 5 Recommendations</h2>
            <div className="mt-2 grid grid-cols-1 gap-3">
              {recommendations.map(a => (
                <AnimeCard key={a.anime_id} anime={a} onWatched={onWatched} onSelect={onSelectSimilar} />
              ))}
              {recommendations.length === 0 && (
                <div className="text-sm text-sky-400">No recommendations yet. Try searching above.</div>
              )}
            </div>

            {searchResults.length > 0 && (
              <div className="mt-8">
                <h2 className="text-lg font-semibold text-cyan-400">Search Results</h2>
                <p className="text-sm text-cyan-600">Click a title to find similar anime.</p>
                <div className="mt-2 grid grid-cols-1 gap-3">
                  {searchResults.map(a => (
                    <AnimeCard key={a.anime_id} anime={a} onWatched={onWatched} onSelect={onSelectSimilar} />
                  ))}
                </div>
              </div>
            )}
          </div>

          <div>
            <h2 className="text-lg font-semibold text-lime-600">Already Watched</h2>
            <div className="mt-2 space-y-2">
              {watched.map(a => (
                <div key={a.anime_id} className="text-sm text-blue-500">{a.title}</div>
              ))}
              {watched.length === 0 && (
                <div className="text-sm text-blue-400">Nothing yet. Mark items as watched to exclude them.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
    </div>
  );
}