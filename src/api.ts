const API = "http://127.0.0.1:8765/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `Request failed (${response.status})`);
  return body as T;
}
const post = (path: string, body?: unknown) => request<any>(path, { method: "POST", body: JSON.stringify(body ?? {}) });

export type Track = {
  id: number; path: string; title: string; artist: string; duration: number;
  genre: string; confidence: number; analyzed: boolean; exists: boolean;
};
export type Playlist = { id: number; name: string; count: number };
export type PlayerStatus = {
  track: Track | null; playing: boolean; length_ms: number; position_ms: number;
  volume: number; mode: string; queue: Track[]; equalizer: { bass: number; mid: number; treble: number }; spectrum?: number[]; player_error?: string | null;
};

export type AIModelStatus = {
  loaded: boolean;
  loading: boolean;
  error: string | null;
  device: string | null;
  architecture: string;
  genres: string[];
  genre_count: number | null;
  loaded_at: string | null;
  checkpoint_ready: boolean;
  labels_ready: boolean;
};

export const api = {
  health: () => request<any>("/health"),
  aiModelStatus: () => request<AIModelStatus>("/ai/model/status"),
  reloadAiModel: () => post("/ai/model/reload"),

  library: (q = "", genre = "all", playlistId?: number | null, folder = "") => request<{tracks:Track[];total:number;analyzed:number;genres:string[]}>(`/library?q=${encodeURIComponent(q)}&genre=${encodeURIComponent(genre)}${playlistId ? `&playlist_id=${playlistId}` : ""}&folder=${encodeURIComponent(folder)}`),
  folders: () => request<string[]>("/folders"),
  scan: (folder: string, replace = false) => post("/library/scan", { folder, replace }),
  clear: () => request<any>("/library", { method: "DELETE" }),
  organize: (destination: string, operation: "copy" | "move") => post("/library/organize", { destination, operation }),
  playlists: () => request<Playlist[]>("/playlists"),
  createPlaylist: (name: string) => post("/playlists", { name }),
  deletePlaylist: (id: number) => request<any>(`/playlists/${id}`, { method: "DELETE" }),
  addToPlaylist: (id: number, trackId: number) => post(`/playlists/${id}/tracks`, { track_id: trackId }),
  addSuggestions: (id: number, trackId: number) => post(`/playlists/${id}/suggestions`, { track_id: trackId }),
  exportPlaylist: (path: string, playlistId?: number | null) => post("/playlists/export", { path, playlist_id: playlistId ?? null }),
  recommendations: (id: number) => request<any[]>(`/recommendations/${id}?limit=8`),
  startAnalysis: () => post("/ai/analyze"),
  analysisStatus: () => request<any>("/ai/status"),
  playerStatus: () => request<PlayerStatus>("/player/status"),
  play: (id: number, playlistId?: number | null) => post("/player/play", { track_id: id, playlist_id: playlistId ?? null }),
  toggle: () => post("/player/toggle"),
  stop: () => post("/player/stop"),
  next: () => post("/player/next"),
  previous: () => post("/player/previous"),
  seek: (position_ms: number) => post("/player/seek", { position_ms }),
  volume: (value: number) => post("/player/volume", { value }),
  mode: (mode: string) => post("/player/mode", { mode }),
  queue: (track_ids: number[]) => post("/player/queue", { track_ids }),
  removeQueue: (index: number) => request<any>(`/player/queue/${index}`, { method: "DELETE" }),
  equalizer: (bass: number, mid: number, treble: number) => post("/player/equalizer", { bass, mid, treble }),
};
