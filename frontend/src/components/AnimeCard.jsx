import React from 'react'

export default function AnimeCard({ anime, onWatched, onSelect }) {
  return (
    <div className="bg-white rounded-lg shadow hover:shadow-md transition p-3 flex gap-3">
      {anime.image_url ? (
        <img src={anime.image_url} alt={anime.title} className="w-20 h-28 object-cover rounded" />
      ) : (
        <div className="w-20 h-28 bg-gray-200 rounded flex items-center justify-center text-xs text-gray-500">No Image</div>
      )}
      <div className="flex-1">
        <div className="flex items-start justify-between">
          <h3 className="font-semibold text-gray-900 cursor-pointer" onClick={() => onSelect?.(anime)}>
            {anime.title}
          </h3>
          <button
            className="text-xs bg-emerald-600 text-white rounded px-2 py-1 hover:bg-emerald-700"
            onClick={() => onWatched?.(anime)}
          >
            Already watched
          </button>
        </div>
        {anime.genres?.length ? (
          <div className="mt-1 text-xs text-gray-600">{anime.genres.join(', ')}</div>
        ) : null}
        {anime.synopsis ? (
          <p className="mt-2 text-sm text-gray-700 line-clamp-3">{anime.synopsis}</p>
        ) : null}
      </div>
    </div>
  )
} 