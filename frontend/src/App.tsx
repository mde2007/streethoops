
import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";

type Court = {
  court_id: number;
  address: string;
  latitude: number;
  longitude: number;
  surface_type: string;
  has_lighting: boolean;
  is_paid: boolean;
  photo_url: string | null;
  expected_players_today: number;
};

type Trainer = {
  trainer_profile_id: number;
  display_name: string;
  about: string;
  specialization: string;
  experience_years: number;
  price_per_hour: number;
  contact_info: string;
  photo_url: string | null;
  average_rating: number | null;
};

type User = {
  user_id: number;
  name: string;
  email: string | null;
  phone: string | null;
  role: string;
};

type LeaderboardEntry = {
  user_id: number;
  user_name: string;
  visits_count: number;
  rank: number;
  updated_at: string;
};

type ApiError = {
  message?: string;
  detail?: string;
  [key: string]: unknown;
};

const API = "/v1";
const tokenKey = "streethoops_access";

async function request<T>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const token = sessionStorage.getItem(tokenKey);
  const headers = new Headers(init.headers);

  if (!(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API}${path}`, {
    ...init,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const body = data as ApiError;

    const message =
      typeof body.message === "string"
        ? body.message
        : typeof body.detail === "string"
          ? body.detail
          : `Ошибка запроса (${response.status})`;

    throw new Error(message);
  }

  return data as T;
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [notice, setNotice] = useState("");

  const navigate = useNavigate();

  useEffect(() => {
    if (!sessionStorage.getItem(tokenKey)) return;

    request<User>("/users/me")
      .then(setUser)
      .catch(() => {
        sessionStorage.removeItem(tokenKey);
        setUser(null);
      });
  }, []);

  function signOut() {
    sessionStorage.removeItem(tokenKey);
    setUser(null);
    setNotice("Вы вышли из аккаунта.");
    navigate("/");
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <Link to="/" className="brand" aria-label="StreetHoops — главная">
          <span className="brand__mark">SH</span>
          <span className="brand__name">
            street<span>hoops</span>
          </span>
        </Link>

        <nav className="main-nav" aria-label="Основная навигация">
          <NavLink to="/" end>Площадки</NavLink>
          <NavLink to="/trainers">Тренеры</NavLink>
          <NavLink to="/profile">Профиль</NavLink>
        </nav>

        <div className="header-account">
          {user ? (
            <>
              <span className="account-name">{user.name}</span>
              <button
                className="button button--ghost button--small"
                onClick={signOut}
              >
                Выйти
              </button>
            </>
          ) : (
            <button
              className="button button--light button--small"
              onClick={() => setAuthOpen(true)}
            >
              Войти
            </button>
          )}
        </div>
      </header>

      {notice && (
        <div className="notice" role="status">
          {notice}
          <button onClick={() => setNotice("")} aria-label="Закрыть">
            ×
          </button>
        </div>
      )}

      <main className="page-wrap">
        <Routes>
          <Route
            path="/"
            element={
              <CourtsPage
                user={user}
                onAuth={() => setAuthOpen(true)}
                notify={setNotice}
              />
            }
          />

          <Route
            path="/trainers"
            element={
              <TrainersPage
                user={user}
                onAuth={() => setAuthOpen(true)}
                notify={setNotice}
              />
            }
          />

          <Route
            path="/profile"
            element={
              <ProfilePage
                user={user}
                onAuth={() => setAuthOpen(true)}
              />
            }
          />

          <Route
            path="*"
            element={
              <section className="empty-state">
                <h2>Страница не найдена</h2>
                <Link to="/">Вернуться к площадкам</Link>
              </section>
            }
          />
        </Routes>
      </main>

      <footer className="site-footer">
        <span>StreetHoops</span>
        <span>Находи площадку. Собирай команду. Играй.</span>
      </footer>

      {authOpen && (
        <AuthModal
          onClose={() => setAuthOpen(false)}
          onSuccess={(nextUser) => {
            setUser(nextUser);
            setAuthOpen(false);
            setNotice(`Добро пожаловать, ${nextUser.name}!`);
          }}
        />
      )}
    </div>
  );
}

function CourtsPage({
  user,
  onAuth,
  notify,
}: {
  user: User | null;
  onAuth: () => void;
  notify: (s: string) => void;
}) {
  const [courts, setCourts] = useState<Court[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [surface, setSurface] = useState("");
  const [lighting, setLighting] = useState("");
  const [paid, setPaid] = useState("");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<number | null>(null);

  const [leaderboardRefresh, setLeaderboardRefresh] = useState(0);

  async function loadCourts() {
    setLoading(true);
    setError("");

    const params = new URLSearchParams();

    if (surface) params.set("surface_type", surface);
    if (lighting) params.set("has_lighting", lighting);
    if (paid) params.set("is_paid", paid);

    try {
      const data = await request<Court[]>(
        `/courts?${params.toString()}`
      );

      setCourts(data);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Не удалось загрузить площадки."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadCourts();
  }, [surface, lighting, paid]);

  const visible = useMemo(
    () =>
      courts.filter((c) =>
        c.address.toLowerCase().includes(query.toLowerCase())
      ),
    [courts, query]
  );

  const active =
    visible.find((c) => c.court_id === selected) ?? visible[0];

  async function checkIn(courtId: number) {
    if (!user) {
      onAuth();
      return;
    }

    try {
      await request(`/courts/${courtId}/checkins`, {
        method: "POST",
        body: JSON.stringify({}),
      });

      setLeaderboardRefresh((v) => v + 1);

      notify("Готово! Ты отметил(а), что будешь сегодня.");
      await loadCourts();
    } catch (e) {
      notify(
        e instanceof Error
          ? e.message
          : "Не удалось создать отметку."
      );
    }
  }

  return (
    <>
      <section className="hero">
        <div className="hero__copy">
          <span className="eyebrow">
            <span className="eyebrow__dot" />
            ГОРОД — ТВОЯ ПЛОЩАДКА
          </span>

          <h1>
            Игра начинается
            <br />
            <em>здесь.</em>
          </h1>

          <p>
            Находи баскетбольные площадки рядом, проверяй условия
            и собирай команду на сегодня.
          </p>

          <a className="button button--orange" href="#court-explorer">
            Найти площадку <span>↘</span>
          </a>
        </div>

        <div className="hero__visual" aria-hidden="true">
          <div className="court-art">
            <div className="court-art__center" />
            <div className="court-art__key court-art__key--left" />
            <div className="court-art__key court-art__key--right" />
            <div className="court-art__label">
              PLAY
              <br />
              OUTSIDE
            </div>
          </div>

          <span className="hero__number">01 / 03</span>
        </div>
      </section>

      <section className="section" id="court-explorer">
        <div className="section-heading">
          <div>
            <span className="eyebrow">ОТКРЫТЫЕ ПЛОЩАДКИ</span>
            <h2>Выбери своё место</h2>
          </div>

          <span className="result-count">
            {visible.length} площадок
          </span>
        </div>

        <div className="filter-bar">
          <label className="search-field">
            <span>⌕</span>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Поиск по адресу"
            />
          </label>

          <select
            aria-label="Покрытие"
            value={surface}
            onChange={(e) => setSurface(e.target.value)}
          >
            <option value="">Любое покрытие</option>
            <option value="asphalt">Асфальт</option>
            <option value="rubber">Резина</option>
            <option value="parquet">Паркет</option>
          </select>

          <select
            aria-label="Освещение"
            value={lighting}
            onChange={(e) => setLighting(e.target.value)}
          >
            <option value="">Освещение: любое</option>
            <option value="true">С освещением</option>
            <option value="false">Без освещения</option>
          </select>

          <select
            aria-label="Стоимость"
            value={paid}
            onChange={(e) => setPaid(e.target.value)}
          >
            <option value="">Любая цена</option>
            <option value="false">Бесплатно</option>
            <option value="true">Платно</option>
          </select>
        </div>

        <div className="explorer-grid">
          <div className="court-list">
            {loading && (
              <div className="inline-state">
                Загружаем площадки…
              </div>
            )}

            {error && (
              <div className="inline-state inline-state--error">
                {error}
                <button
                  className="text-button"
                  onClick={() => void loadCourts()}
                >
                  Повторить
                </button>
              </div>
            )}

            {!loading && !error && visible.length === 0 && (
              <div className="inline-state">
                Площадки не найдены. Попробуй изменить фильтры.
              </div>
            )}

            {visible.map((court, index) => (
              <article
                key={court.court_id}
                className={`court-card ${
                  active?.court_id === court.court_id
                    ? "court-card--active"
                    : ""
                }`}
              >
                <button
                  className="court-card__select"
                  onClick={() => setSelected(court.court_id)}
                  aria-label={`Показать ${court.address} на карте`}
                >
                  <span className="court-card__index">
                    {String(index + 1).padStart(2, "0")}
                  </span>

                  <span className="court-card__body">
                    <strong>{court.address}</strong>

                    <span>
                      {surfaceLabel(court.surface_type)} ·{" "}
                      {court.is_paid ? "Платная" : "Бесплатная"}
                    </span>

                    <span className="court-card__meta">
                      {court.has_lighting
                        ? "☼ Освещение"
                        : "◌ Без освещения"}
                      {" · "}♟ {court.expected_players_today ?? 0} сегодня
                    </span>
                  </span>

                  <span className="court-card__arrow">↗</span>
                </button>

                <button
                  className="button button--dark button--checkin"
                  onClick={() => void checkIn(court.court_id)}
                >
                  {user ? "Я буду сегодня" : "Отметиться"}
                </button>
              </article>
            ))}
          </div>

          <div className="map-panel">
            {active ? (
              <MapContainer
                center={[active.latitude, active.longitude]}
                zoom={13}
                scrollWheelZoom={false}
                className="map-panel__map"
                key={`${active.court_id}-${active.latitude}`}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />

                {visible.map((c) => (
                  <Marker
                    key={c.court_id}
                    position={[c.latitude, c.longitude]}
                    icon={courtIcon}
                  >
                    <Popup>
                      <strong>{c.address}</strong>
                      <br />
                      {surfaceLabel(c.surface_type)}
                    </Popup>
                  </Marker>
                ))}
              </MapContainer>
            ) : (
              <div className="map-empty">
                Карта появится после загрузки площадок
              </div>
            )}

            <div className="map-caption">
              <span className="map-caption__pin">●</span>
              <span>{active?.address ?? "Площадки на карте"}</span>
              <span className="map-caption__tag">OPEN MAP</span>
            </div>
          </div>
        </div>

        {active && (
          <CourtLeaderboard
            courtId={active.court_id}
            currentUserId={user?.user_id}
            refreshKey={leaderboardRefresh}
          />
        )}
      </section>

      <section className="callout">
        <div>
          <span className="eyebrow">НЕ ХВАТАЕТ ПЛОЩАДКИ?</span>
          <h2>
            Добавь своё место
            <br />
            для игры.
          </h2>
        </div>

        <p>
          Помоги баскетбольному сообществу находить новые места.
          Новые площадки проходят модерацию перед публикацией.
        </p>

        <button
          className="button button--light"
          onClick={() =>
            notify(
              user
                ? "Форма добавления площадки будет следующим этапом развития интерфейса."
                : "Войди, чтобы предложить новую площадку."
            )
          }
        >
          {user ? "Предложить площадку" : "Войти и предложить"} ↗
        </button>
      </section>
    </>
  );
}

const courtIcon = L.divIcon({
  className: "court-map-marker",
  html: "<span></span>",
  iconSize: [24, 24],
  iconAnchor: [12, 12],
});

function surfaceLabel(value: string) {
  return (
    {
      asphalt: "Асфальт",
      rubber: "Резина",
      parquet: "Паркет",
    } as Record<string, string>
  )[value] ?? value;
}

/* Лидерборд конкретной площадки */

function CourtLeaderboard({
  courtId,
  currentUserId,
  refreshKey,
}: {
  courtId: number;
  currentUserId?: number;
  refreshKey: number;
}) {
  const [players, setPlayers] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadLeaderboard() {
    setLoading(true);
    setError("");

    try {
      const data = await request<LeaderboardEntry[]>(
        `/courts/${courtId}/leaderboard?page=1&limit=10`
      );

      setPlayers(data);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Не удалось загрузить рейтинг."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadLeaderboard();
  }, [courtId, refreshKey]);

  return (
    <div className="leaderboard">
      <div className="leaderboard__heading">
        <div>
          <span className="eyebrow">СООБЩЕСТВО ПЛОЩАДКИ</span>
          <h2>Лидерборд игроков</h2>
          <p>Рейтинг по количеству отметок на этой площадке.</p>
        </div>

        <button
          className="button button--ghost button--small"
          onClick={() => void loadLeaderboard()}
          disabled={loading}
        >
          {loading ? "Загрузка…" : "Обновить ↻"}
        </button>
      </div>

      {loading && (
        <div className="inline-state">
          Загружаем рейтинг игроков…
        </div>
      )}

      {error && (
        <div className="inline-state inline-state--error">
          {error}
          <button
            className="text-button"
            onClick={() => void loadLeaderboard()}
          >
            Повторить
          </button>
        </div>
      )}

      {!loading && !error && players.length === 0 && (
        <div className="inline-state">
          Пока нет участников рейтинга. Отметься на площадке,
          чтобы попасть в лидерборд!
        </div>
      )}

      {!loading && !error && players.length > 0 && (
        <div className="leaderboard__list">
          {players.map((player) => (
            <div
              className={`leaderboard__row ${
                player.user_id === currentUserId
                  ? "leaderboard__row--current"
                  : ""
              }`}
              key={player.user_id}
            >
              <span className="leaderboard__rank">
                {player.rank === 1
                  ? "🥇"
                  : player.rank === 2
                    ? "🥈"
                    : player.rank === 3
                      ? "🥉"
                      : `#${player.rank}`}
              </span>

              <div className="leaderboard__player">
                <strong>
                  {player.user_name || `Игрок #${player.user_id}`}
                </strong>

                {player.user_id === currentUserId && (
                  <span className="leaderboard__you">Это вы</span>
                )}
              </div>

              <span className="leaderboard__score">
                {player.visits_count}
                <small>отметок</small>
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function TrainersPage({
  user,
  onAuth,
  notify,
}: {
  user: User | null;
  onAuth: () => void;
  notify: (s: string) => void;
}) {
  const [trainers, setTrainers] = useState<Trainer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [sort, setSort] = useState("rating_desc");
  const [showForm, setShowForm] = useState(false);

  async function load() {
    setLoading(true);
    setError("");

    const params = new URLSearchParams({ sort });

    if (specialization) {
      params.set("specialization", specialization);
    }

    try {
      setTrainers(
        await request<Trainer[]>(`/trainers?${params.toString()}`)
      );
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Не удалось загрузить тренеров."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [specialization, sort]);

  return (
    <>
      <section className="page-intro">
        <span className="eyebrow">ТРЕНИРУЙСЯ С ЛУЧШИМИ</span>

        <h1>
          Найди своего
          <br />
          <em>тренера.</em>
        </h1>

        <p>
          Каталог специалистов, которые помогут прокачать технику,
          бросок и уверенность на площадке.
        </p>

        <button
          className="button button--orange"
          onClick={() => (user ? setShowForm((v) => !v) : onAuth())}
        >
          {showForm ? "Скрыть форму" : "Стать тренером"} ↗
        </button>
      </section>

      {showForm && (
        <TrainerForm
          onCreated={() => {
            setShowForm(false);
            void load();
            notify("Профиль тренера создан.");
          }}
        />
      )}

      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">СПЕЦИАЛИСТЫ СООБЩЕСТВА</span>
            <h2>Каталог тренеров</h2>
          </div>

          <span className="result-count">
            {trainers.length} профилей
          </span>
        </div>

        <div className="filter-bar">
          <label className="search-field">
            <span>⌕</span>
            <input
              value={specialization}
              onChange={(e) => setSpecialization(e.target.value)}
              placeholder="Специализация, например бросок"
            />
          </label>

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            aria-label="Сортировка"
          >
            <option value="rating_desc">Сначала с высоким рейтингом</option>
            <option value="experience_desc">Больше опыта</option>
            <option value="price_asc">Сначала дешевле</option>
            <option value="price_desc">Сначала дороже</option>
          </select>
        </div>

        {loading && (
          <div className="inline-state">Загружаем каталог…</div>
        )}

        {error && (
          <div className="inline-state inline-state--error">
            {error}
            <button className="text-button" onClick={() => void load()}>
              Повторить
            </button>
          </div>
        )}

        {!loading && !error && trainers.length === 0 && (
          <div className="inline-state">
            Пока нет опубликованных профилей. Можно стать первым тренером.
          </div>
        )}

        <div className="trainer-grid">
          {trainers.map((t) => (
            <article className="trainer-card" key={t.trainer_profile_id}>
              <div className="trainer-card__top">
                <div className="trainer-avatar">
                  {t.display_name.slice(0, 1).toUpperCase()}
                </div>

                <span className="trainer-rating">
                  ★ {t.average_rating ?? "Новый"}
                </span>
              </div>

              <h3>{t.display_name}</h3>
              <p className="trainer-specialty">{t.specialization}</p>

              <p className="trainer-about">
                {t.about ||
                  "Тренер StreetHoops. Свяжитесь со специалистом, чтобы обсудить программу занятий."}
              </p>

              <div className="trainer-stats">
                <span>
                  <b>{t.experience_years}</b> лет опыта
                </span>

                <span>
                  <b>
                    {Number(t.price_per_hour).toLocaleString("ru-RU")} ₽
                  </b>
                  / час
                </span>
              </div>

              <a
                className="button button--dark button--wide"
                href={`mailto:${t.contact_info}`}
                onClick={(e) => {
                  if (!t.contact_info.includes("@")) {
                    e.preventDefault();
                    notify(`Контакт тренера: ${t.contact_info}`);
                  }
                }}
              >
                Связаться ↗
              </a>
            </article>
          ))}
        </div>
      </section>
    </>
  );
}

function TrainerForm({ onCreated }: { onCreated: () => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");

    const data = Object.fromEntries(new FormData(e.currentTarget).entries());

    try {
      await request("/trainers", {
        method: "POST",
        body: JSON.stringify({
          ...data,
          experience_years: Number(data.experience_years),
          price_per_hour: Number(data.price_per_hour),
        }),
      });

      onCreated();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Не удалось создать профиль."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="form-panel" onSubmit={submit}>
      <div className="section-heading">
        <div>
          <span className="eyebrow">НОВЫЙ ПРОФИЛЬ</span>
          <h2>Расскажи о себе</h2>
        </div>
      </div>

      <div className="form-grid">
        <label>
          Имя в каталоге
          <input name="display_name" required minLength={2} />
        </label>

        <label>
          Специализация
          <input
            name="specialization"
            required
            placeholder="Например, техника броска"
          />
        </label>

        <label>
          Опыт, лет
          <input name="experience_years" type="number" min="0" required />
        </label>

        <label>
          Цена за час, ₽
          <input name="price_per_hour" type="number" min="0" required />
        </label>

        <label className="form-grid__full">
          Контакты
          <input
            name="contact_info"
            required
            placeholder="Телефон, email или мессенджер"
          />
        </label>

        <label className="form-grid__full">
          О себе
          <textarea name="about" rows={3} />
        </label>
      </div>

      {error && <p className="form-error">{error}</p>}

      <button className="button button--orange" disabled={busy}>
        {busy ? "Сохраняем…" : "Опубликовать профиль"}
      </button>
    </form>
  );
}

function ProfilePage({
  user,
  onAuth,
}: {
  user: User | null;
  onAuth: () => void;
}) {
  const [checkins, setCheckins] = useState<
    Array<Record<string, unknown>>
  >([]);

  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;

    request<Array<Record<string, unknown>>>("/users/me/checkins")
      .then(setCheckins)
      .catch((e) =>
        setError(
          e instanceof Error ? e.message : "Ошибка загрузки."
        )
      );
  }, [user]);

  if (!user) {
    return (
      <section className="empty-state">
        <span className="eyebrow">ЛИЧНЫЙ КАБИНЕТ</span>

        <h1>
          Твой баскетбольный
          <br />
          <em>профиль.</em>
        </h1>

        <p>
          Войди, чтобы посмотреть свои отметки и данные аккаунта.
        </p>

        <button className="button button--orange" onClick={onAuth}>
          Войти в аккаунт
        </button>
      </section>
    );
  }

  return (
    <section className="section profile-section">
      <span className="eyebrow">ЛИЧНЫЙ КАБИНЕТ</span>

      <h1>
        Привет, <em>{user.name}.</em>
      </h1>

      <div className="profile-card">
        <div className="profile-avatar">
          {user.name.slice(0, 1).toUpperCase()}
        </div>

        <div>
          <h2>{user.name}</h2>
          <p>{user.email || user.phone || "Контакт не указан"}</p>

          <span className="role-pill">
            {user.role === "admin" ? "Администратор" : "Игрок"}
          </span>
        </div>
      </div>

      <div className="section-heading">
        <div>
          <span className="eyebrow">ТВОЯ АКТИВНОСТЬ</span>
          <h2>Мои отметки</h2>
        </div>

        <span className="result-count">
          {checkins.length} записей
        </span>
      </div>

      {error && (
        <div className="inline-state inline-state--error">{error}</div>
      )}

      {checkins.length === 0 && !error ? (
        <div className="inline-state">
          Пока нет отметок. Найди площадку и присоединяйся к игре!
        </div>
      ) : (
        <div className="checkin-list">
          {checkins.map((item, i) => (
            <div
              className="checkin-row"
              key={String(item.checkin_id ?? i)}
            >
              <span>Площадка #{String(item.court_id ?? "—")}</span>
              <b>{String(item.checkin_date ?? "")}</b>
              <span>{String(item.status ?? "")}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function AuthModal({
  onClose,
  onSuccess,
}: {
  onClose: () => void;
  onSuccess: (user: User) => void;
}) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");

    const values = Object.fromEntries(new FormData(e.currentTarget).entries());

    try {
      if (mode === "register") {
        await request("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            name: values.name,
            email: values.email || null,
            phone: values.phone || null,
            password: values.password,
          }),
        });
      }

      const result = await request<{
        access_token: string;
        user: User;
      }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          login:
            mode === "register"
              ? values.email || values.phone
              : values.login,
          password: values.password,
        }),
      });

      sessionStorage.setItem(tokenKey, result.access_token);
      onSuccess(result.user);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Не удалось выполнить вход."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="auth-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
      >
        <button
          className="modal-close"
          onClick={onClose}
          aria-label="Закрыть"
        >
          ×
        </button>

        <span className="eyebrow">СООБЩЕСТВО STREETHOOPS</span>

        <h2 id="auth-title">
          {mode === "login" ? "С возвращением." : "Присоединяйся."}
        </h2>

        <div className="auth-tabs">
          <button
            className={mode === "login" ? "is-active" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Вход
          </button>

          <button
            className={mode === "register" ? "is-active" : ""}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Регистрация
          </button>
        </div>

        <form onSubmit={submit} className="auth-form">
          {mode === "register" ? (
            <>
              <label>
                Имя
                <input name="name" required minLength={2} />
              </label>

              <label>
                Email
                <input name="email" type="email" />
              </label>

              <label>
                Телефон
                <input name="phone" placeholder="+7XXXXXXXXXX" />
              </label>
            </>
          ) : (
            <label>
              Email или телефон
              <input name="login" required />
            </label>
          )}

          <label>
            Пароль
            <input
              name="password"
              type="password"
              required
              minLength={8}
            />
          </label>

          {error && <p className="form-error">{error}</p>}

          <button
            className="button button--orange button--wide"
            disabled={busy}
          >
            {busy
              ? "Подождите…"
              : mode === "login"
                ? "Войти"
                : "Создать аккаунт"}
          </button>
        </form>
      </section>
    </div>
  );
}

export default App;
