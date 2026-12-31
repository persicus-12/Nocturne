import { openUrl } from "@tauri-apps/plugin-opener";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { open, save } from "@tauri-apps/plugin-dialog";
import {
  Activity, Album, ArrowDownToLine, ArrowLeft, ArrowRight, AudioLines, BarChart3,
  ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Disc3, FolderPlus, Headphones,
  Home, Library, ListMusic, ListOrdered, ListPlus, LoaderCircle, MoreHorizontal, Music2, Pause,
  Play, Plus, Radio, Repeat2, Search, Settings2, Shuffle, SkipBack, SkipForward,
  SlidersHorizontal, Sparkles, Trash2, Upload, Volume1, Volume2, VolumeX, WandSparkles,
  X, Zap, Github,
} from "lucide-react";
import { api, type PlayerStatus, type Playlist, type Track } from "./api";

type Page = "home" | "discover" | "library" | "playlists" | "ai" | "equalizer" | "queue" | "settings";
type Lang = "en" | "fa";

const copy = {
  en: {
    home:"Overview", discover:"Discover", library:"Your library", playlists:"Playlists", ai:"AI studio", eq:"Equalizer", queue:"Up next", settings:"Settings",
    search:"Search your library", vibeWarning:"This song might be slightly different from your current vibe.", greeting:"YOUR PERSONAL LISTENING ROOM", headline:"A little more\nroom for music.", sub:"Your collection, understood. Find a thread, follow a feeling, and let the next record find you.", addFolder:"Add music folder", analyze:"Analyze collection", collection:"THE COLLECTION", tracks:"Tracks", analyzed:"AI analyzed", genres:"Genres found", recently:"Recently in rotation", picks:"Made from your listening", openLibrary:"Open library", allTracks:"All tracks", allGenres:"All genres", title:"Title", artist:"Artist", genre:"Genre", duration:"Time", actions:"Actions", play:"Play", previous:"Previous", next:"Next", addQueue:"Add to queue", addPlaylist:"Add to playlist", noTracks:"Your library is waiting.", noTracksSub:"Bring in a folder of music to start building your listening room.", browse:"Choose a music folder", newPlaylist:"New playlist", deletePlaylist:"Delete playlist", export:"Export M3U", addSuggestions:"Add similar tracks", nowPlaying:"NOW PLAYING", noPlayback:"Choose a record to begin", volume:"Volume", normal:"In order", shuffle:"Shuffle", similar:"Similar", aiMode:"AI mode", shuffleMode:"Shuffle mode", shuffleOff:"Shuffle off", playing:"Playing", paused:"Paused", aiTitle:"Listen closer.", aiSub:"Your local genre model reads the texture of each track, then builds a musical fingerprint for similarity discovery.", runAnalysis:"Run genre analysis", analyzing:"Analyzing your collection", ready:"Ready to analyze", progress:"Progress", model:"MODEL", device:"DEVICE", eqTitle:"Shape the room.", eqSub:"A three-band tone control applied directly to the VLC playback engine.", bass:"Bass", mid:"Mid", treble:"Treble", flat:"Reset to flat", save:"Save settings", queueEmpty:"Nothing queued yet", queueSub:"Add a track to the queue and keep the listening session moving.", libraryTitle:"The record shelf", librarySub:"Every track you have brought into Nocturne.", discoverTitle:"Follow a sound.", discoverSub:"Start with a track you love. The similarity engine will find the closest musical neighbors in your collection.", selectTrack:"Select a track from your library to reveal its closest matches.", playlistsTitle:"Your mixtapes", playlistsSub:"Small worlds, made by you.", create:"Create playlist", settingsTitle:"A considered setup.", settingsSub:"Your library and analysis stay local to this computer.", language:"Interface language", connected:"Local engine connected", disconnected:"Engine unavailable", emptyRecommendations:"No recommendations yet. Analyze tracks to build their musical fingerprints.", clear:"Clear library", organize:"Organize by genre", copyFiles:"Copy files", moveFiles:"Move files", chooseDestination:"Choose destination folder", confirmClear:"Clear all indexed tracks? Your audio files will not be deleted.", added:"Added", remove:"Remove", playingFrom:"NOW PLAYING FROM YOUR LIBRARY", durationLabel:"DURATION", status:"ENGINE STATUS", noGenre:"Unclassified", recentEmpty:"Play a track and it will appear here.", playlistPrompt:"Name your playlist", selectPlaylist:"Choose a playlist", saved:"Equalizer saved", error:"Something went wrong", close:"Close", scanDone:"Folder indexed", copied:"Copied", moved:"Moved", failed:"Failed", clearDone:"Library cleared", noPlaylist:"No playlists yet", genreMap:"GENRE MAP", libraryCount:"IN YOUR LIBRARY", loading:"Loading your library…", gpu:"GPU acceleration", cpu:"CPU fallback",
  },
  fa: {
    home:"خانه", discover:"کشف موسیقی", library:"کتابخانه", playlists:"پلی‌لیست‌ها", ai:"استودیوی هوش مصنوعی", eq:"اکولایزر", queue:"صف پخش", settings:"تنظیمات",
    search:"جستجو در کتابخانه", vibeWarning:"این آهنگ ممکن است کمی با حال‌وهوای فعلی شما متفاوت باشد.", greeting:"اتاق شنیداری شخصی شما", headline:"فضایی بیشتر\nبرای موسیقی.", sub:"مجموعه شما، با درک موسیقایی. یک حس را دنبال کنید و بگذارید قطعه بعدی شما را پیدا کند.", addFolder:"افزودن پوشه موسیقی", analyze:"تحلیل مجموعه", collection:"مجموعه شما", tracks:"قطعه‌ها", analyzed:"تحلیل‌شده با هوش مصنوعی", genres:"ژانرهای کشف‌شده", recently:"تازه در گردش", picks:"بر اساس شنیده‌های شما", openLibrary:"کتابخانه", allTracks:"همه قطعه‌ها", allGenres:"همه ژانرها", title:"عنوان", artist:"هنرمند", genre:"ژانر", duration:"زمان", actions:"عملیات", play:"پخش", previous:"قبلی", next:"بعدی", addQueue:"افزودن به صف", addPlaylist:"افزودن به پلی‌لیست", noTracks:"کتابخانه شما منتظر است.", noTracksSub:"برای شروع، یک پوشه موسیقی اضافه کنید.", browse:"انتخاب پوشه موسیقی", newPlaylist:"پلی‌لیست جدید", deletePlaylist:"حذف پلی‌لیست", export:"خروجی M3U", addSuggestions:"افزودن قطعه‌های مشابه", nowPlaying:"اکنون در حال پخش", noPlayback:"برای شروع یک قطعه انتخاب کنید", volume:"بلندی صدا", normal:"ترتیبی", shuffle:"تصادفی", similar:"مشابه", aiMode:"حالت هوشمند", shuffleMode:"حالت تصادفی", shuffleOff:"پخش ترتیبی", playing:"در حال پخش", paused:"متوقف", aiTitle:"دقیق‌تر گوش کنید.", aiSub:"مدل ژانر محلی بافت هر قطعه را می‌خواند و برای کشف موسیقی مشابه، اثر انگشت موسیقایی می‌سازد.", runAnalysis:"شروع تحلیل ژانر", analyzing:"در حال تحلیل مجموعه", ready:"آماده تحلیل", progress:"پیشرفت", model:"مدل", device:"دستگاه", eqTitle:"صدای فضا را شکل دهید.", eqSub:"کنترل سه‌باندی صدا مستقیماً روی موتور پخش VLC اعمال می‌شود.", bass:"باس", mid:"میانی", treble:"زیر", flat:"بازنشانی", save:"ذخیره تنظیمات", queueEmpty:"صف خالی است", queueSub:"قطعه‌ای به صف اضافه کنید تا شنیدن ادامه پیدا کند.", libraryTitle:"قفسه موسیقی", librarySub:"تمام قطعه‌هایی که به نوکتورن آورده‌اید.", discoverTitle:"یک صدا را دنبال کنید.", discoverSub:"با قطعه‌ای که دوست دارید شروع کنید؛ موتور شباهت نزدیک‌ترین همسایه‌های موسیقایی را پیدا می‌کند.", selectTrack:"برای دیدن نزدیک‌ترین قطعه‌ها، از کتابخانه انتخاب کنید.", playlistsTitle:"میکس‌تیپ‌های شما", playlistsSub:"دنیاهای کوچک، ساخته شما.", create:"ساخت پلی‌لیست", settingsTitle:"تنظیمات سنجیده.", settingsSub:"کتابخانه و تحلیل روی همین رایانه باقی می‌مانند.", language:"زبان رابط", connected:"موتور محلی متصل است", disconnected:"موتور در دسترس نیست", emptyRecommendations:"هنوز پیشنهادی نیست. ابتدا قطعه‌ها را تحلیل کنید.", clear:"پاک‌کردن کتابخانه", organize:"مرتب‌سازی بر اساس ژانر", copyFiles:"کپی فایل‌ها", moveFiles:"انتقال فایل‌ها", chooseDestination:"انتخاب پوشه مقصد", confirmClear:"تمام قطعه‌های فهرست‌شده پاک شوند؟ فایل‌های صوتی حذف نمی‌شوند.", added:"افزوده شد", remove:"حذف", playingFrom:"اکنون از کتابخانه شما پخش می‌شود", durationLabel:"مدت", status:"وضعیت موتور", noGenre:"دسته‌بندی نشده", recentEmpty:"یک قطعه پخش کنید تا اینجا نمایش داده شود.", playlistPrompt:"نام پلی‌لیست", selectPlaylist:"انتخاب پلی‌لیست", saved:"اکولایزر ذخیره شد", error:"مشکلی رخ داد", close:"بستن", scanDone:"پوشه فهرست شد", copied:"کپی شد", moved:"منتقل شد", failed:"ناموفق", clearDone:"کتابخانه پاک شد", noPlaylist:"هنوز پلی‌لیستی ندارید", genreMap:"نقشه ژانرها", libraryCount:"در کتابخانه شما", loading:"در حال بارگذاری کتابخانه…", gpu:"شتاب‌دهی GPU", cpu:"پردازنده", 
  }
};

const formatTime = (seconds: number) => {
  if (!Number.isFinite(seconds) || seconds <= 0) return "0:00";
  return `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
};
const palette = ["#d9b8a4", "#b7c1ad", "#c7b9d1", "#d8c28e", "#9fbac0", "#d4a9a2", "#aeb4ca"];
function coverColor(seed: number) { return palette[Math.abs(seed) % palette.length]; }
function initials(track?: Track | null) { return (track?.title || "N").split(/\s+/).slice(0, 2).map(s => s[0]).join("").toUpperCase(); }

function Artwork({ track, size = "medium", index = 0 }: { track?: Track | null; size?: "small" | "medium" | "large" | "hero"; index?: number }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [track?.id]);
  return <div className={`artwork artwork-${size}`} style={{ "--cover": coverColor(track?.id ?? index), "--cover-index": index } as CSSProperties}>
    <div className="artwork-grain"/><div className="artwork-orbit orbit-one"/><div className="artwork-orbit orbit-two"/>
    <span className="artwork-mark">{initials(track)}</span><span className="artwork-caption">NOCTURNE · {String((track?.id ?? index) + 1).padStart(2, "0")}</span>
    {track?.id && !failed && <img className="embedded-cover" src={`http://127.0.0.1:8765/api/tracks/${track.id}/cover`} alt="" onError={() => setFailed(true)} draggable={false}/>}
  </div>;
}

function IconButton({ title, onClick, children, active = false, subtle = false, disabled = false }: { title: string; onClick: () => void; children: ReactNode; active?: boolean; subtle?: boolean; disabled?: boolean }) {
  return <button className={`icon-button ${active ? "is-active" : ""} ${subtle ? "subtle" : ""}`} title={title} aria-label={title} onClick={onClick} disabled={disabled}>{children}</button>;
}

export default function App() {
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem("nocturne-lang") as Lang) || "en");
  const [theme, setTheme] = useState<"light" | "dark">(() => (localStorage.getItem("nocturne-theme") as "light" | "dark") || "light");
  const t = copy[lang];
  const rtl = lang === "fa";
  const [page, setPage] = useState<Page>("home");
  const [health, setHealth] = useState<any>(null);
  const [error, setError] = useState("");
  const [tracks, setTracks] = useState<Track[]>([]);
  const [total, setTotal] = useState(0);
  const [analyzed, setAnalyzed] = useState(0);
  const [genres, setGenres] = useState<string[]>([]);
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [folders, setFolders] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [genreFilter, setGenreFilter] = useState("all");
  const [folderFilter, setFolderFilter] = useState("");
  const [playlistFilter, setPlaylistFilter] = useState<number | null>(null);
  const [selectedTrack, setSelectedTrack] = useState<number | null>(null);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [status, setStatus] = useState<PlayerStatus | null>(null);
  const [analysis, setAnalysis] = useState<any>({ running: false, done: 0, total: 0, ok: 0, failed: [] });

  const [aiModel, setAiModel] = useState<any>(null);
  const [aiModelBusy, setAiModelBusy] = useState(false);
  const [aiModelMessage, setAiModelMessage] = useState("");

  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [volume, setVolume] = useState(72);
  const [eq, setEq] = useState({ bass: 50, mid: 50, treble: 50 });
  const [recent, setRecent] = useState<Track[]>([]);
  const [showAddMenu, setShowAddMenu] = useState<string | false>(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [bulkPlaylist, setBulkPlaylist] = useState<number | "">("");
  const [dialog, setDialog] = useState<{type:"create"|"clear"|"delete"; id?:number} | null>(null);
  const [dialogValue, setDialogValue] = useState("");
  const lastPlaybackTrackId = useRef<number | null>(null);

  const selected = useMemo(() => tracks.find(x => x.id === selectedTrack) || status?.track || null, [tracks, selectedTrack, status?.track]);
  const playerTrack = status?.track || null;

  const refreshLibrary = useCallback(async () => {
    const result = await api.library(search, genreFilter, playlistFilter, folderFilter);
    setTracks(result.tracks); setTotal(result.total); setAnalyzed(result.analyzed); setGenres(result.genres);
  }, [search, genreFilter, playlistFilter, folderFilter]);
  const refreshPlaylists = useCallback(async () => setPlaylists(await api.playlists()), []);
  const refreshFolders = useCallback(async () => setFolders(await api.folders()), []);

  const run = useCallback(async (action: () => Promise<any>, success?: string) => {
    setError("");
    try { const result = await action(); if (success) setNotice(success); return result; }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); return null; }
  }, []);

  useEffect(() => { if (!bulkPlaylist && playlists.length) setBulkPlaylist(playlists[0].id); }, [playlists, bulkPlaylist]);
  useEffect(() => { localStorage.setItem("nocturne-lang", lang); document.documentElement.lang = lang; document.documentElement.dir = rtl ? "rtl" : "ltr"; }, [lang, rtl]);
  useEffect(() => { localStorage.setItem("nocturne-theme", theme); document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => {
    api.health().then(setHealth).catch(e => setError(e.message));
    refreshLibrary().catch(e => setError(e.message)); refreshPlaylists().catch(() => {}); refreshFolders().catch(() => {});
    api.playerStatus().then(s => { setStatus(s); setVolume(s.volume); setEq(s.equalizer); lastPlaybackTrackId.current = s.track?.id ?? null; if (s.track) setSelectedTrack(s.track.id); }).catch(() => {});
  }, []);
  useEffect(() => { refreshLibrary().catch(e => setError(e.message)); }, [refreshLibrary]);
  useEffect(() => {
    const timer = window.setInterval(() => {
      api.health().then(setHealth).catch(() => {});
      api.playerStatus().then(s => {
        setStatus(s); setVolume(s.volume); setEq(s.equalizer);
        const observedTrackId = s.track?.id ?? null;
        if (observedTrackId !== lastPlaybackTrackId.current) {
          lastPlaybackTrackId.current = observedTrackId;
          if (observedTrackId !== null) setSelectedTrack(observedTrackId);
        }
        if (s.track) setRecent(old => [s.track!, ...old.filter(x => x.id !== s.track!.id)].slice(0, 8));
      }).catch(() => {});
      api.analysisStatus().then(setAnalysis).catch(() => {});
    }, 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    if (!selectedTrack) { setRecommendations([]); return; }
    let cancelled = false;
    setRecommendations([]);
    api.recommendations(selectedTrack)
      .then(items => { if (!cancelled) setRecommendations(items); })
      .catch(() => { if (!cancelled) setRecommendations([]); });
    return () => { cancelled = true; };
  }, [selectedTrack]);
  useEffect(() => { if (!notice) return; const timer = window.setTimeout(() => setNotice(""), 3000); return () => window.clearTimeout(timer); }, [notice]);

  const chooseFolder = async () => {
    try {
      const selectedPath = await open({ directory: true, multiple: false, title: t.browse });
      if (typeof selectedPath === "string") {
        const result = await run(() => api.scan(selectedPath), t.scanDone);
        if (result) { await refreshLibrary(); await refreshFolders(); await refreshPlaylists(); }
      }
    } catch { setError("Folder selection is available in the desktop app."); }
  };
  const scanReplace = async () => {
    if (!window.confirm("Replace the indexed library? Audio files will remain untouched.")) return;
    try { const selectedPath = await open({ directory: true, multiple: false, title: t.browse }); if (typeof selectedPath === "string") { const result = await run(() => api.scan(selectedPath, true), t.scanDone); if (result) await refreshLibrary(); } } catch (e) { setError(String(e)); }
  };
  const clearLibrary = async () => setDialog({ type: "clear" });
  const playTrack = async (id: number) => { const result = await run(() => api.play(id, playlistFilter)); if (result) { setSelectedTrack(id); const found = tracks.find(x => x.id === id); if (found) setRecent(old => [found, ...old.filter(x => x.id !== id)].slice(0, 8)); } };
  const setPlaybackMode = async (mode: "normal" | "shuffle" | "similar") => {
    const result = await run(() => api.mode(mode));
    if (result) {
      const fresh = await api.playerStatus();
      setStatus(fresh);
    }
  };
  const cyclePlaybackMode = async () => {
    const current = status?.mode || "normal";
    const next = current === "normal" ? "shuffle" : current === "shuffle" ? "similar" : "normal";
    await setPlaybackMode(next);
  };
  const skipNext = async () => {
    const result = await run(() => api.next());
    if (!result) return;
    if (result.track?.id) {
      lastPlaybackTrackId.current = result.track.id;
      setSelectedTrack(result.track.id);
    }
    const fresh = await api.playerStatus();
    setStatus(fresh);
    if (fresh.track) {
      lastPlaybackTrackId.current = fresh.track.id;
      setSelectedTrack(fresh.track.id);
    }
  };
  const skipPrevious = async () => {
    const result = await run(() => api.previous());
    if (!result) return;
    if (result.track?.id) {
      lastPlaybackTrackId.current = result.track.id;
      setSelectedTrack(result.track.id);
    }
    const fresh = await api.playerStatus();
    setStatus(fresh);
    if (fresh.track) {
      lastPlaybackTrackId.current = fresh.track.id;
      setSelectedTrack(fresh.track.id);
    }
  };
  const addQueue = async (id: number) => { await run(() => api.queue([id]), t.added); };
  const createPlaylist = async () => { setDialogValue(""); setDialog({ type: "create" }); };
  const submitDialog = async () => {
    if (!dialog) return;
    const current = dialog;
    setDialog(null);
    if (current.type === "create") {
      if (!dialogValue.trim()) return;
      const result = await run(() => api.createPlaylist(dialogValue.trim()));
      if (result) { await refreshPlaylists(); setPlaylistFilter(result.id); setPage("playlists"); }
    } else if (current.type === "clear") {
      const result = await run(() => api.clear(), t.clearDone);
      if (result) { setSelectedTrack(null); setPlaylistFilter(null); await refreshLibrary(); await refreshFolders(); }
    } else if (current.type === "delete" && current.id) {
      const result = await run(() => api.deletePlaylist(current.id!));
      if (result) { if (playlistFilter === current.id) setPlaylistFilter(null); await refreshPlaylists(); await refreshLibrary(); }
    }
  };
  const addSimilarToPlaylist = async () => { if (!selectedTrack || !bulkPlaylist) return; const result = await run(() => api.addSuggestions(bulkPlaylist, selectedTrack), t.added); if (result) await refreshPlaylists(); };
  const startAnalysis = async () => { const result = await run(() => api.startAnalysis()); if (result?.started) setNotice(t.analyzing); else if (result?.message) setNotice(result.message); };
  const exportPlaylist = async () => { try { const path = await save({ title: t.export, defaultPath: playlistFilter ? `${playlists.find(p => p.id === playlistFilter)?.name || "playlist"}.m3u8` : "nocturne-library.m3u8", filters: [{ name: "M3U playlist", extensions: ["m3u8", "m3u"] }] }); if (path) await run(() => api.exportPlaylist(path, playlistFilter), t.export); } catch (e) { setError(String(e)); } };
  const organize = async (operation: "copy" | "move") => { try { const path = await open({ directory: true, multiple: false, title: t.chooseDestination }); if (typeof path === "string") { const result = await run(() => api.organize(path, operation)); if (result) { setNotice(`${t.moved}: ${result.moved} · ${t.copied}: ${result.copied} · ${t.failed}: ${result.failed}`); await refreshLibrary(); await refreshFolders(); } } } catch (e) { setError(String(e)); } };
  const removePlaylist = async (id: number) => setDialog({ type: "delete", id });
  const setEQ = (key: "bass" | "mid" | "treble", value: number) => { const next = { ...eq, [key]: value }; setEq(next); api.equalizer(next.bass, next.mid, next.treble).catch(e => setError(e.message)); };

  const nav: { id: Page; label: string; icon: any; group: string }[] = [
    { id:"home", label:t.home, icon:Home, group:"LISTEN" }, { id:"discover", label:t.discover, icon:Sparkles, group:"LISTEN" },
    { id:"library", label:t.library, icon:Library, group:"YOUR MUSIC" }, { id:"playlists", label:t.playlists, icon:ListMusic, group:"YOUR MUSIC" },
    { id:"ai", label:t.ai, icon:WandSparkles, group:"STUDIO" }, { id:"equalizer", label:t.eq, icon:SlidersHorizontal, group:"STUDIO" }, { id:"queue", label:t.queue, icon:AudioLines, group:"STUDIO" },
  ];
  const title = nav.find(n => n.id === page)?.label || t.settings;
  const currentPlaylist = playlists.find(p => p.id === playlistFilter);

  const trackTable = (rows: Track[], showIndex = true) => <div className="track-table-wrap"><table className="track-table"><thead><tr><th className="number-col">#</th><th>{t.title}</th><th>{t.genre}</th><th>{t.duration}</th><th></th></tr></thead><tbody>{rows.map((track, i) => <tr key={track.id} className={playerTrack?.id === track.id ? "is-current" : ""} onDoubleClick={() => playTrack(track.id)}>
    <td className="number-col"><button className="row-play" onClick={() => playTrack(track.id)}>{playerTrack?.id === track.id && status?.playing ? <AudioLines size={15}/> : <span>{String(i + 1).padStart(2,"0")}</span>}</button></td>
    <td><div className="track-cell"><Artwork track={track} size="small" index={i}/><div className="track-copy"><button className="track-title" onClick={() => { setPage("discover"); playTrack(track.id); }}>{track.title}</button><span>{track.artist}</span></div></div></td>
    <td><span className={`genre-pill genre-${(track.genre || "unknown").toLowerCase().replace(/[^a-z]/g,"")}`}>{track.genre || t.noGenre}</span></td>
    <td className="muted-cell">{formatTime(track.duration)}</td>
    <td><div className="row-actions"><IconButton title={t.addQueue} subtle onClick={() => addQueue(track.id)}><ListPlus size={16}/></IconButton><div className="menu-wrap"><IconButton title={t.actions} subtle onClick={() => setShowAddMenu(showAddMenu === `track-${track.id}` ? false : `track-${track.id}`)}><MoreHorizontal size={17}/></IconButton>{showAddMenu === `track-${track.id}` && <div className="popover-menu"><span className="popover-heading">{t.addPlaylist}</span>{playlists.length ? playlists.map(playlist=><button key={playlist.id} onClick={() => { run(() => api.addToPlaylist(playlist.id, track.id), t.added).then(()=>refreshPlaylists()); setShowAddMenu(false); }}><Plus size={14}/>{playlist.name}</button>) : <button onClick={() => { createPlaylist(); setShowAddMenu(false); }}><Plus size={14}/>{t.newPlaylist}</button>}<button onClick={() => { addQueue(track.id); setShowAddMenu(false); }}><ListPlus size={14}/>{t.addQueue}</button></div>}</div></div></td>
  </tr>)}</tbody></table></div>;

  const renderHome = () => <>
    <section className="welcome-hero">
      <div className="hero-copy"><span className="eyebrow"><span className="eyebrow-dot"/>{t.greeting}</span><h1>{t.headline.split("\n").map((line,i)=><span key={i}>{line}{i===0 && <br/>}</span>)}</h1><p>{t.sub}</p><div className="hero-actions"><button className="button button-ink" onClick={chooseFolder}><FolderPlus size={16}/>{t.addFolder}</button><button className="button button-quiet" onClick={startAnalysis}><Sparkles size={16}/>{t.analyze}</button></div></div>
      <div className="hero-art"><div className="hero-disc"><div className="disc-grooves"/><div className="disc-label"><span>NOCTURNE</span><strong>01</strong></div></div><div className="hero-note note-a">SIDE A <span>—</span> THE COLLECTION</div><div className="hero-note note-b">LISTEN<br/>WITH INTENTION</div><div className="hero-art-index">N° 001</div></div>
      <div className="hero-footer"><span>EST. FOR THE LOVE OF LISTENING</span><span>VOL. 01&nbsp;&nbsp; / &nbsp;&nbsp;{new Date().getFullYear()}</span></div>
    </section>
    <section className="stat-grid"><div className="stat-card"><span>{t.tracks}</span><strong>{total.toLocaleString()}</strong><small>01 / COLLECTION</small></div><div className="stat-card"><span>{t.analyzed}</span><strong>{analyzed.toLocaleString()}</strong><small>{total ? Math.round(analyzed / total * 100) : 0}% {t.progress.toLowerCase()}</small></div><div className="stat-card"><span>{t.genres}</span><strong>{genres.length.toString().padStart(2,"0")}</strong><small>02 / CLASSIFICATION</small></div><div className="stat-card stat-card-note"><span>THE NOCTURNE INDEX</span><strong>Good music<br/>stays with you.</strong><small>CURATED BY YOUR OWN EARS</small></div></section>
    <section className="section-block"><div className="section-heading"><div><span className="eyebrow">01 — THE LISTENING LOG</span><h2>{t.recently}</h2></div><button className="text-link" onClick={() => setPage("library")}>{t.openLibrary}<ArrowRight size={15}/></button></div>
      {recent.length ? <div className="recent-grid">{recent.slice(0,4).map((track,i)=><button className="recent-card" key={track.id} onClick={() => playTrack(track.id)}><Artwork track={track} size="medium" index={i}/><span className="recent-title">{track.title}</span><span className="recent-artist">{track.artist}</span></button>)}</div> : <div className="quiet-empty"><Disc3 size={22}/><span>{t.recentEmpty}</span></div>}
    </section>
    <section className="section-block section-last"><div className="section-heading"><div><span className="eyebrow">02 — YOUR RECORD SHELF</span><h2>{t.allTracks}</h2></div><button className="text-link" onClick={() => setPage("library")}>{t.openLibrary}<ArrowRight size={15}/></button></div>{tracks.length ? trackTable(tracks.slice(0,5)) : <EmptyState title={t.noTracks} sub={t.noTracksSub} action={t.browse} onAction={chooseFolder}/>}</section>
  </>;

  const renderLibrary = () => <><PageIntro eyebrow="THE ARCHIVE / 01" title={currentPlaylist?.name || t.libraryTitle} sub={t.librarySub} action={<button className="button button-ink" onClick={chooseFolder}><FolderPlus size={15}/>{t.addFolder}</button>}/>
    <div className="library-toolbar"><div className="search-field"><Search size={16}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder={t.search}/>{search && <button onClick={() => setSearch("")}><X size={14}/></button>}</div><select value={genreFilter} onChange={e => setGenreFilter(e.target.value)}><option value="all">{t.allGenres}</option>{genres.map(g=><option key={g}>{g}</option>)}</select><select value={folderFilter} onChange={e => setFolderFilter(e.target.value)}><option value="">{t.allTracks}</option>{folders.map(f=><option key={f} value={f}>{f.split(/[\\/]/).pop()}</option>)}</select><button className="button button-outline" onClick={exportPlaylist}><ArrowDownToLine size={15}/>{t.export}</button></div>
    <div className="library-summary"><span>{tracks.length} {t.tracks.toLowerCase()}</span><span>{analyzed} {t.analyzed.toLowerCase()}</span><button className="text-link" onClick={scanReplace}>{t.addFolder} <ChevronDown size={14}/></button></div>
    {tracks.length ? trackTable(tracks) : <EmptyState title={t.noTracks} sub={t.noTracksSub} action={t.browse} onAction={chooseFolder}/>}
  </>;

  const renderDiscover = () => <><PageIntro eyebrow="THE LISTENING ROOM / 02" title={t.discoverTitle} sub={t.discoverSub}/>
    <div className="discover-layout"><div className="discover-feature"><span className="eyebrow">A STARTING POINT</span>{selected ? <><div className="discover-selected"><Artwork track={selected} size="large"/><div><h3>{selected.title}</h3><p>{selected.artist}</p><span className="genre-pill">{selected.genre}</span></div></div><div className="section-heading compact"><div><span className="eyebrow">SIMILARITY / COSINE DISTANCE</span><h2>Near this record</h2></div><div className="recommend-actions"><span className="micro-count">{recommendations.length} MATCHES</span>{playlists.length>0&&<><select aria-label={t.selectPlaylist} value={bulkPlaylist} onChange={e=>setBulkPlaylist(Number(e.target.value))}><option value="">{t.selectPlaylist}</option>{playlists.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select><button className="text-link" onClick={addSimilarToPlaylist}>{t.addSuggestions}</button></>}</div></div>{recommendations.some(item => item.vibe_warning) && <div className="vibe-warning-banner"><span className="vibe-warning-mark">i</span><span>{t.vibeWarning}</span></div>}{recommendations.length ? <div className="recommendation-list">{recommendations.map((item,i)=><div className={`recommendation-row ${item.vibe_warning ? "recommendation-row-warn" : ""}`} key={item.id}><span className="recommend-index">{String(i+1).padStart(2,"0")}</span><Artwork track={{...item, title:item.title, artist:item.artist} as Track} size="small" index={i}/><div className="recommend-copy"><strong>{item.title}</strong><span>{item.artist} · {item.genre || t.noGenre}{item.vibe_warning && <em className="vibe-shift-tag">VIBE SHIFT</em>}</span></div><span className="match-score">{item.vibe_score ?? Math.max(0,100-Math.round(item.distance*100))}%</span><IconButton title={t.play} onClick={() => playTrack(item.id)}><Play size={15}/></IconButton><IconButton title={t.addQueue} subtle onClick={() => addQueue(item.id)}><ListPlus size={15}/></IconButton></div>)}</div> : <div className="quiet-empty"><Sparkles size={20}/><span>{t.emptyRecommendations}</span></div>}</> : <div className="discover-empty"><div className="orbit-art"><div/><div/><div/></div><h3>{t.selectTrack}</h3><button className="button button-ink" onClick={() => setPage("library")}>{t.openLibrary}<ArrowRight size={15}/></button></div>}</div><aside className="discover-aside"><span className="eyebrow">THE ENGINE</span><div className="aside-number">03</div><h3>Listen for the likeness.</h3><p>Genre labels are only the beginning. Nocturne compares the learned feature vectors behind each track to find the music that feels related.</p><div className="aside-rule"/><div className="aside-metric"><span>METHOD</span><strong>KNN / COSINE</strong></div><div className="aside-metric"><span>FEATURE SPACE</span><strong>EFF-B3 EMBEDDINGS</strong></div><button className="text-link" onClick={() => setPage("ai")}>Explore AI studio <ArrowRight size={14}/></button></aside></div>
  </>;

  const renderPlaylists = () => <><PageIntro eyebrow="PERSONAL EDITIONS / 03" title={t.playlistsTitle} sub={t.playlistsSub} action={<button className="button button-ink" onClick={createPlaylist}><Plus size={15}/>{t.create}</button>}/>
    {playlists.length ? <div className="playlist-grid">{playlists.map((p,i)=><div className={`playlist-card ${playlistFilter===p.id?"selected":""}`} key={p.id}><button className="playlist-art-button" onClick={() => {setPlaylistFilter(p.id);setPage("library");}}><div className="playlist-art" style={{"--cover":coverColor(i+2)} as CSSProperties}><span>NOCTURNE</span><strong>{String(i+1).padStart(2,"0")}</strong><i/></div><span className="playlist-play"><Play size={18} fill="currentColor"/></span></button><div className="playlist-meta"><div><h3>{p.name}</h3><span>{p.count} {t.tracks.toLowerCase()}</span></div><button className="icon-button subtle" onClick={() => removePlaylist(p.id)} title={t.deletePlaylist}><Trash2 size={16}/></button></div><button className="text-link" onClick={() => {setPlaylistFilter(p.id);setPage("library");}}>Open edition <ArrowRight size={14}/></button></div>)}</div> : <EmptyState title={t.noPlaylist} sub={t.playlistsSub} action={t.create} onAction={createPlaylist}/>}
  </>;

  const renderAI = () => <><PageIntro eyebrow="NOCTURNE INTELLIGENCE / 04" title={t.aiTitle} sub={t.aiSub} action={<button className="button button-ink" onClick={startAnalysis} disabled={analysis.running}><Sparkles size={15}/>{analysis.running ? t.analyzing : t.runAnalysis}</button>}/>
    <div className="ai-hero"><div className="ai-visual"><div className="ai-orbit orbit-a"/><div className="ai-orbit orbit-b"/><div className="ai-core"><AudioLines size={38}/></div><span className="ai-orbit-label label-one">MEL / 128</span><span className="ai-orbit-label label-two">B3 / 1536</span><span className="ai-orbit-label label-three">KNN / COS</span></div><div className="ai-hero-copy"><span className="eyebrow">LOCAL INFERENCE · PRIVATE BY DESIGN</span><h2>Every track has<br/>a fingerprint.</h2><p>Eleven thirty-second windows are sampled from each track. The model reads their Mel Spectrograms, classifies the genre, and averages deep features into a normalized embedding.</p><div className="ai-tags"><span>EfficientNet-B3</span><span>Librosa</span><span>Cosine similarity</span></div></div></div>
    <div className="ai-metrics"><div><span>{t.model}</span><strong>EfficientNet-B3</strong><small>8 OUTPUT CLASSES</small></div><div><span>{t.device}</span><strong>{health?.device === "cuda" ? health.gpu || "CUDA" : "CPU"}</strong><small>{health?.device === "cuda" ? "CUDA ACCELERATION" : "AUTOMATIC FALLBACK"}</small></div><div><span>EMBEDDINGS</span><strong>1,536-D</strong><small>L2 NORMALIZED</small></div><div><span>CLASSIFIED</span><strong>{analyzed} / {total}</strong><small>{total ? Math.round(analyzed/total*100) : 0}% COMPLETE</small></div></div>
    {health && !health.checkpoint_ready && <div className="inline-error">The EfficientNet checkpoint is not present at models/efficientnet_b3_full/best_model_full.pth. Copy your recovered checkpoint into that location before running analysis.</div>}<div className="analysis-panel"><div className="section-heading"><div><span className="eyebrow">BATCH PROCESSING</span><h2>{analysis.running ? t.analyzing : t.ready}</h2></div><span className={`status-tag ${analysis.running?"working":""}`}><i/>{analysis.running ? "PROCESSING" : "IDLE"}</span></div><div className="progress-track"><div style={{width:`${analysis.total ? analysis.done/analysis.total*100 : 0}%`}}/></div><div className="progress-meta"><span>{analysis.done || 0} / {analysis.total || 0} {t.tracks.toLowerCase()}</span><strong>{analysis.total ? Math.round(analysis.done/analysis.total*100) : 0}%</strong></div>{analysis.error && <div className="inline-error">{analysis.error}</div>}{analysis.failed?.length > 0 && <p className="muted-cell">{analysis.failed.length} files could not be analyzed. Details are in the local AI log.</p>}</div>
  </>;

  const renderEQ = () => <><PageIntro eyebrow="PLAYBACK CRAFT / 05" title={t.eqTitle} sub={t.eqSub}/><div className="eq-page"><div className="eq-console"><div className="eq-console-top"><span className="eyebrow">TONE CONTROL / VLC ENGINE</span><span className="status-tag"><i/>LIVE</span></div><div className="eq-curve"><svg viewBox="0 0 640 180" preserveAspectRatio="none"><defs><linearGradient id="eqfill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#b65f43" stopOpacity=".24"/><stop offset="100%" stopColor="#b65f43" stopOpacity="0"/></linearGradient></defs><path d={`M0 112 C70 ${112-(eq.bass-50)*.8}, 100 ${112-(eq.bass-50)*.8}, 160 112 S250 ${112-(eq.mid-50)*.8}, 320 112 S480 ${112-(eq.treble-50)*.8}, 640 112 L640 180 L0 180 Z`} fill="url(#eqfill)"/><path d={`M0 112 C70 ${112-(eq.bass-50)*.8}, 100 ${112-(eq.bass-50)*.8}, 160 112 S250 ${112-(eq.mid-50)*.8}, 320 112 S480 ${112-(eq.treble-50)*.8}, 640 112`} fill="none" stroke="#b65f43" strokeWidth="3" strokeLinecap="round"/></svg><div className="eq-grid-lines"><i/><i/><i/><i/></div></div><div className="eq-sliders">{(["bass","mid","treble"] as const).map((key,i)=><div className="eq-band" key={key}><div className="eq-band-top"><span>{t[key]}</span><strong>{eq[key]}</strong></div><input type="range" min="0" max="100" value={eq[key]} onChange={e => setEQ(key,Number(e.target.value))}/><div className="range-labels"><span>−20 dB</span><span>FLAT</span><span>+20 dB</span></div><div className="eq-frequency">{["60 — 310 Hz","600 Hz — 3 kHz","6 — 16 kHz"][i]}</div></div>)}</div><div className="eq-actions"><button className="button button-quiet" onClick={() => {setEq({bass:50,mid:50,treble:50});api.equalizer(50,50,50).catch(e=>setError(e.message));}}>{t.flat}</button><button className="button button-ink" onClick={() => run(()=>api.equalizer(eq.bass,eq.mid,eq.treble),t.saved)}>{t.save}</button></div></div><aside className="eq-aside"><span className="eyebrow">A NOTE ON TONE</span><h3>Small adjustments.<br/>A different room.</h3><p>The three controls map to the ten-band VLC equalizer. Changes are applied immediately to the active playback session and saved to your local profile.</p><div className="aside-rule"/><div className="aside-metric"><span>LOW / 3 BANDS</span><strong>{Math.round((eq.bass-50)/50*20)} dB</strong></div><div className="aside-metric"><span>MID / 3 BANDS</span><strong>{Math.round((eq.mid-50)/50*20)} dB</strong></div><div className="aside-metric"><span>HIGH / 4 BANDS</span><strong>{Math.round((eq.treble-50)/50*20)} dB</strong></div></aside></div></>;

  const renderQueue = () => <><PageIntro eyebrow="THE SESSION / 06" title={t.queue} sub={t.queueSub}/><div className="queue-page"><div className="queue-current"><span className="eyebrow">{t.nowPlaying}</span>{playerTrack ? <div className="queue-current-track"><Artwork track={playerTrack} size="large"/><div><h2>{playerTrack.title}</h2><p>{playerTrack.artist}</p><span className="genre-pill">{playerTrack.genre}</span></div></div> : <div className="quiet-empty">{t.noPlayback}</div>}<div className="queue-mode"><span className="eyebrow">PLAYBACK ORDER</span><div className="mode-switch">{([["normal",ListOrdered,t.shuffleOff],["shuffle",Shuffle,t.shuffleMode],["similar",Sparkles,t.aiMode]] as const).map(([mode,Icon,label])=><button key={mode} className={status?.mode===mode?"active":""} aria-pressed={status?.mode===mode} onClick={()=>setPlaybackMode(mode)}><Icon size={15}/>{label}</button>)}</div></div></div><div className="queue-list"><div className="section-heading compact"><div><span className="eyebrow">UP NEXT</span><h2>{status?.queue.length || 0} {t.tracks.toLowerCase()}</h2></div></div>{status?.queue.length ? status.queue.map((track,i)=><div className="queue-row" key={`${track.id}-${i}`}><span>{String(i+1).padStart(2,"0")}</span><Artwork track={track} size="small" index={i}/><div><strong>{track.title}</strong><small>{track.artist}</small></div><span className="muted-cell">{formatTime(track.duration)}</span><IconButton title={t.remove} subtle onClick={()=>api.removeQueue(i).then(()=>api.playerStatus().then(setStatus))}><X size={15}/></IconButton></div>) : <div className="quiet-empty"><ListMusic size={20}/>{t.queueEmpty}</div>}</div></div></>;


  useEffect(() => {
    let active = true;

    const refreshModelStatus = () => {
      api.aiModelStatus()
        .then(data => { if (active) setAiModel(data); })
        .catch(() => {});
    };

    refreshModelStatus();
    const timer = window.setInterval(refreshModelStatus, 5000);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const loadOrReloadAiModel = async () => {
    if (aiModelBusy || analysis.running) return;

    setAiModelBusy(true);
    setAiModelMessage("");

    try {
      const result = await api.reloadAiModel();
      const status = await api.aiModelStatus();
      setAiModel(status);
      setAiModelMessage(result.message || "AI model loaded successfully.");
    } catch (error: any) {
      setAiModelMessage(error.message || "Could not load the AI model.");
      api.aiModelStatus().then(setAiModel).catch(() => {});
    } finally {
      setAiModelBusy(false);
    }
  };

  const renderSettings = () => <><PageIntro eyebrow="PREFERENCES / 07" title={t.settingsTitle} sub={t.settingsSub}/><div className="settings-list"><div className="settings-row"><div><strong>{t.language}</strong><p>Choose the language used across Nocturne.</p></div><div className="segmented"><button className={lang==="en"?"active":""} onClick={()=>setLang("en")}>English</button><button className={lang==="fa"?"active":""} onClick={()=>setLang("fa")}>فارسی</button></div></div><div className="settings-row"><div><strong>Appearance</strong><p>Keep the original light theme or switch to a dark listening room.</p></div><div className="segmented"><button className={theme==="light"?"active":""} onClick={()=>setTheme("light")}>Light</button><button className={theme==="dark"?"active":""} onClick={()=>setTheme("dark")}>Dark</button></div></div><div className="settings-row"><div><strong>{t.status}</strong><p>{health?.device === "cuda" ? `${health.gpu} · ${t.gpu}` : `Python ${health?.python || "—"} · ${t.cpu}`} {health?.player_error ? `· ${health.player_error}` : ""}</p></div><span className={`status-tag ${health?.player_ready?"":"offline"}`}><i/>{health?.player_ready?t.connected:t.disconnected}</span></div>{/* NOCTURNE_AI_MODEL_MANAGER */}
    <div className="settings-row">
      <div>
        <strong>AI Model Manager</strong>
        <p>Manage your local EfficientNet-B3 music classification model.</p>
        <p>
          Architecture: {aiModel?.architecture || "EfficientNet-B3"}
          {" · "}
          Genres: {aiModel?.genre_count ?? 8}
          {" · "}
          Device: {aiModel?.device?.toUpperCase() || "CPU"}
        </p>
        <p>
          Checkpoint: {aiModel?.checkpoint_ready ? "Available" : "Missing"}
          {" · "}
          Labels: {aiModel?.labels_ready ? "Available" : "Missing"}
        </p>
        {aiModelMessage && <p className="muted-cell">{aiModelMessage}</p>}
        {aiModel?.error && <div className="inline-error">{aiModel.error}</div>}
      </div>
      <div className="settings-actions">
        <span className={`status-tag ${aiModel?.loaded ? "" : "offline"}`}>
          <i/>
          {aiModel?.loaded ? "MODEL LOADED" : "NOT LOADED"}
        </span>
        <button
          className="button button-outline"
          disabled={aiModelBusy || analysis.running || !aiModel?.checkpoint_ready || !aiModel?.labels_ready}
          onClick={loadOrReloadAiModel}
        >
          {aiModelBusy ? "Loading..." : aiModel?.loaded ? "Reload Model" : "Load Model"}
        </button>
      </div>
    </div>
    <div className="settings-row"><div><strong>{t.organize}</strong><p>Copy or move analyzed audio into genre folders.</p></div><div className="settings-actions"><button className="button button-outline" onClick={()=>organize("copy")}>{t.copyFiles}</button><button className="button button-outline" onClick={()=>organize("move")}>{t.moveFiles}</button></div></div><div className="settings-row"><div><strong>{t.export}</strong><p>Save the current library or playlist as an M3U file.</p></div><button className="button button-outline" onClick={exportPlaylist}><ArrowDownToLine size={15}/>{t.export}</button></div><div className="settings-row"><div><strong>GitHub</strong><p>Powered by persicus-12</p></div><a className="button button-outline github-link" href="https://github.com/persicus-12" onClick={(event) => { event.preventDefault(); void openUrl("https://github.com/persicus-12"); }}><Github size={15}/>GitHub profile<ArrowRight size={14}/></a></div><div className="settings-row danger-row"><div><strong>{t.clear}</strong><p>Remove indexed tracks from the database. Audio files remain on disk.</p></div><button className="button button-danger" onClick={clearLibrary}><Trash2 size={15}/>{t.clear}</button></div></div></>;

  const renderPage = () => {
    switch(page) { case "home": return renderHome(); case "discover": return renderDiscover(); case "library": return renderLibrary(); case "playlists": return renderPlaylists(); case "ai": return renderAI(); case "equalizer": return renderEQ(); case "queue": return renderQueue(); case "settings": return renderSettings(); }
  };

  return <div className={`app-shell ${rtl?"rtl":""}`} data-theme={theme}>
    <aside className={`sidebar ${mobileNav?"mobile-open":""}`}>
      <div className="brand"><div className="brand-symbol"><Disc3 size={22}/></div><div><strong>NOCTURNE</strong><span>LISTENING, CONSIDERED.</span></div><button className="mobile-close" onClick={()=>setMobileNav(false)}><X size={18}/></button></div>
      <div className="sidebar-scroll">{["LISTEN","YOUR MUSIC","STUDIO"].map(group=><div className="nav-group" key={group}><span className="nav-caption">{group}</span>{nav.filter(n=>n.group===group).map(item=>{const Icon=item.icon;return <button key={item.id} className={`nav-item ${page===item.id?"active":""}`} onClick={()=>{setPage(item.id);setMobileNav(false);}}><Icon size={17} strokeWidth={1.8}/><span>{item.label}</span>{item.id==="ai"&&analysis.running&&<i className="nav-live"/>}</button>})}</div>)}
        <div className="sidebar-playlists"><div className="sidebar-playlist-heading"><span className="nav-caption">YOUR EDITIONS</span><button onClick={createPlaylist}><Plus size={15}/></button></div>{playlists.slice(0,6).map(p=><button className="sidebar-playlist" key={p.id} onClick={()=>{setPlaylistFilter(p.id);setPage("library");}}><span className="playlist-dot"/>{p.name}</button>)}{!playlists.length&&<small className="sidebar-hint">Your mixtapes live here.</small>}</div>
      </div>
      <div className="sidebar-bottom"><button className={`nav-item ${page==="settings"?"active":""}`} onClick={()=>setPage("settings")}><Settings2 size={17}/><span>{t.settings}</span></button><div className="sidebar-engine"><span className={`engine-indicator ${health?.player_ready?"":"offline"}`}/><div><strong>{health?.player_ready?"AUDIO ENGINE READY":"AUDIO ENGINE UNAVAILABLE"}</strong><small>{health?.device === "cuda" ? "CUDA ACCELERATED" : "ON-DEVICE PROCESSING"}</small></div></div><div className="sidebar-version">NOCTURNE DESKTOP <span>1.0.0</span><a href="https://github.com/persicus-12" onClick={(event) => { event.preventDefault(); void openUrl("https://github.com/persicus-12"); }}>Powered by persicus-12 <Github size={11}/></a></div></div>
    </aside>
    {mobileNav&&<button className="mobile-scrim" onClick={()=>setMobileNav(false)} aria-label="Close navigation"/>}
    <main className="main-shell"><header className="topbar"><div className="topbar-left"><button className="mobile-menu" onClick={()=>setMobileNav(true)}><ListMusic size={20}/></button><span className="breadcrumb">NOCTURNE <ChevronRight size={13}/><strong>{title.toUpperCase()}</strong></span></div><div className="topbar-right"><div className="top-search"><Search size={15}/><input placeholder={t.search} value={search} onChange={e=>{setSearch(e.target.value);if(page!=="library")setPage("library");}}/><kbd>⌘ K</kbd></div><button className="language-toggle" onClick={()=>setLang(lang==="en"?"fa":"en")}>{lang==="en"?"FA":"EN"}</button><div className={`connection-dot ${health?.ok?"":"offline"}`} title={health?.player_ready?t.connected:t.disconnected}/></div></header>
      <div className="page-scroll"><AnimatePresence mode="wait"><motion.div key={page} className="page-content" initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-5}} transition={{duration:.2}}>{renderPage()}</motion.div></AnimatePresence></div>
    </main>
    <footer className="player-bar"><div className="player-track">{playerTrack ? <><Artwork track={playerTrack} size="small"/><div className="player-track-copy"><strong>{playerTrack.title}</strong><span>{playerTrack.artist}</span></div><button className="player-heart" title="Current track"><Disc3 size={16}/></button></> : <div className="player-placeholder"><div className="mini-disc"><Disc3 size={19}/></div><div><strong>{t.noPlayback}</strong><span>NOCTURNE / PLAYER</span></div></div>}</div><div className="player-center"><div className="player-controls"><IconButton title={status?.mode==="similar"?t.aiMode:status?.mode==="shuffle"?t.shuffleMode:t.shuffleOff} subtle active={status?.mode!=="normal"} onClick={cyclePlaybackMode}>{status?.mode==="similar"?<Sparkles size={16}/>:status?.mode==="shuffle"?<Shuffle size={16}/>:<ListOrdered size={16}/>}</IconButton><IconButton title={t.previous} subtle onClick={skipPrevious}><SkipBack size={18} fill="currentColor"/></IconButton><button className="main-play" onClick={()=>api.toggle().then(()=>api.playerStatus().then(setStatus)).catch(e=>setError(e.message))}>{status?.playing?<Pause size={18} fill="currentColor"/>:<Play size={18} fill="currentColor"/>}</button><IconButton title={t.next} subtle onClick={skipNext}><SkipForward size={18} fill="currentColor"/></IconButton></div><div className="player-spectrum" aria-label="Mel spectrogram playback visualization">{(status?.spectrum || []).map((value,index)=><i key={index} style={{height:`${Math.max(2, value*16)}px`,opacity:.35+value*.65}}/>)}</div><div className="player-progress"><span>{formatTime((status?.position_ms||0)/1000)}</span><input aria-label="Seek" type="range" min="0" max={Math.max(1,status?.length_ms||1)} value={Math.min(status?.position_ms||0,status?.length_ms||1)} onChange={e=>api.seek(Number(e.target.value)).catch(()=>{})}/><span>{formatTime((status?.length_ms||0)/1000)}</span></div></div><div className="player-extras"><button className="queue-shortcut" onClick={()=>setPage("queue")}><ListMusic size={17}/><span>{status?.queue.length||0}</span></button><div className="volume-control">{volume===0?<VolumeX size={17}/>:volume<45?<Volume1 size={17}/>:<Volume2 size={17}/>}<input aria-label={t.volume} type="range" min="0" max="100" value={volume} onChange={e=>{setVolume(Number(e.target.value));api.volume(Number(e.target.value)).catch(()=>{});}}/></div><button className="eq-shortcut" onClick={()=>setPage("equalizer")}><SlidersHorizontal size={17}/></button></div></footer>
    <AnimatePresence>{(notice||error)&&<motion.div className={`toast ${error?"toast-error":""}`} initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} exit={{opacity:0,y:8}}><span>{error||notice}</span><button onClick={()=>{setError("");setNotice("");}}><X size={14}/></button></motion.div>}</AnimatePresence>
    <AnimatePresence>{dialog&&<motion.div className="dialog-backdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} onMouseDown={e=>{if(e.target===e.currentTarget)setDialog(null);}}><motion.div className="dialog-card" initial={{opacity:0,y:12,scale:.98}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:8,scale:.98}}><span className="eyebrow">NOCTURNE / CONFIRMATION</span><button className="dialog-close" onClick={()=>setDialog(null)}><X size={17}/></button><h2>{dialog.type==="create"?t.newPlaylist:dialog.type==="clear"?t.clear:t.deletePlaylist}</h2><p>{dialog.type==="create"?t.playlistPrompt:dialog.type==="clear"?t.confirmClear:`${t.deletePlaylist}? Your audio files will not be deleted.`}</p>{dialog.type==="create"&&<input autoFocus value={dialogValue} onChange={e=>setDialogValue(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")submitDialog();}} placeholder={t.playlistPrompt}/>}<div className="dialog-actions"><button className="button button-quiet" onClick={()=>setDialog(null)}>{t.close}</button><button className={`button ${dialog.type==="clear"||dialog.type==="delete"?"button-danger":"button-ink"}`} onClick={submitDialog}>{dialog.type==="create"?t.create:dialog.type==="clear"?t.clear:t.deletePlaylist}</button></div></motion.div></motion.div>}</AnimatePresence>
  </div>;
}

function PageIntro({ eyebrow, title, sub, action }: { eyebrow:string; title:string; sub:string; action?:ReactNode }) {
  return <div className="page-intro"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{sub}</p></div>{action&&<div className="page-intro-action">{action}</div>}</div>;
}
function EmptyState({ title, sub, action, onAction }: { title:string; sub:string; action:string; onAction:()=>void }) {
  return <div className="empty-state"><div className="empty-art"><Disc3 size={38}/><span/></div><h3>{title}</h3><p>{sub}</p><button className="button button-ink" onClick={onAction}><FolderPlus size={15}/>{action}</button></div>;
}
