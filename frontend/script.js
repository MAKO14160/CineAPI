
const API_URL = window.location.origin;

let token = "";
let movies = [];
let editingId = null;

const $ = id => document.getElementById(id);


// Mostrar mensajes
function notify(message, error = false) {
    $("message").textContent = message;
    $("message").classList.toggle("error", error);
}


// Realizar peticiones a FastAPI
async function api(endpoint, method = "GET", data = null) {

    const headers = {};

    if (data !== null) {
        headers["Content-Type"] = "application/json";
    }

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(
        `${API_URL}${endpoint}`,
        {
            method,
            headers,
            body: data === null
                ? undefined
                : JSON.stringify(data)
        }
    );

    const result = await response.json().catch(() => ({}));

    if (!response.ok) {

        if (
            token &&
            (response.status === 401 || response.status === 403)
        ) {
            logout();
        }

        const detail = typeof result.detail === "string"
            ? result.detail
            : `Error HTTP ${response.status}`;

        throw new Error(detail);
    }

    return result;
}


// Inicio de sesion
$("loginForm").addEventListener("submit", async event => {

    event.preventDefault();

    const button = event.currentTarget.querySelector("button");

    button.disabled = true;

    notify("Conectando con la API...");

    try {

        const result = await api("/login", "POST", {
            email: $("email").value,
            password: $("password").value
        });

        token = result.token;

        $("password").value = "";
        $("loginSection").hidden = true;
        $("dashboard").hidden = false;
        $("logout").hidden = false;

        await loadMovies();

        if (token) {
            notify("Sesion iniciada correctamente.");
        }

    } catch (error) {

        notify(error.message, true);

    } finally {

        button.disabled = false;

    }
});


// Cerrar sesion
function logout() {

    token = "";
    movies = [];

    $("dashboard").hidden = true;
    $("logout").hidden = true;
    $("loginSection").hidden = false;
    $("movieEditor").hidden = true;

    $("loginForm").reset();
    $("moviesList").replaceChildren();

    notify("Sesion cerrada.");
}

$("logout").addEventListener("click", logout);


// Consultar peliculas
async function loadMovies() {

    try {

        movies = await api("/movies");

        $("movieCount").textContent = movies.length;
        $("apiStatus").textContent = "Conectada";

        renderMovies();

    } catch (error) {

        $("apiStatus").textContent = "Sin conexion";

        notify(error.message, true);

        throw error;
    }
}


// Crear elementos de texto de forma segura
function element(tag, text, className = "") {

    const node = document.createElement(tag);

    node.textContent = text;
    node.className = className;

    return node;
}


// Mostrar peliculas
function renderMovies() {

    const container = $("moviesList");

    container.replaceChildren();

    const search = $("search").value.toLowerCase();

    const filtered = movies.filter(movie =>
        movie.title.toLowerCase().includes(search) ||
        movie.category.toLowerCase().includes(search)
    );

    if (filtered.length === 0) {

        container.append(
            element("p", "No se encontraron peliculas.")
        );

        return;
    }

    filtered.forEach(movie => {

        const card = document.createElement("article");

        card.className = "movie-card";

        card.append(
            element("div", "CINE", "movie-icon"),
            element("h3", movie.title),
            element(
                "p",
                `${movie.year} | ${movie.category}`,
                "movie-meta"
            ),
            element("p", movie.overview),
            element("p", `${movie.rating}/10`, "rating")
        );

        const actions = document.createElement("div");

        actions.className = "actions";

        const edit = element("button", "Editar", "secondary");

        const remove = element("button", "Eliminar", "danger");

        edit.addEventListener("click", () => {
            openEditor(movie);
        });

        remove.addEventListener("click", () => {
            deleteMovie(movie.id);
        });

        actions.append(edit, remove);

        card.append(actions);

        container.append(card);
    });
}


// Buscar peliculas
$("search").addEventListener("input", renderMovies);


// Abrir formulario de registro o edicion
function openEditor(movie = null) {

    $("movieForm").reset();

    editingId = movie ? movie.id : null;

    $("movieEditor").hidden = false;

    $("formTitle").textContent = movie
        ? "Editar pelicula"
        : "Nueva pelicula";

    if (movie) {

        $("title").value = movie.title;
        $("overview").value = movie.overview;
        $("year").value = movie.year;
        $("rating").value = movie.rating;
        $("category").value = movie.category;

    }

    $("movieEditor").scrollIntoView({
        behavior: "smooth"
    });
}

$("newMovie").addEventListener("click", () => {
    openEditor();
});

$("cancelEdit").addEventListener("click", () => {

    $("movieEditor").hidden = true;
    editingId = null;

});


// Registrar o actualizar pelicula
$("movieForm").addEventListener("submit", async event => {

    event.preventDefault();

    const button = event.currentTarget.querySelector(
        'button[type="submit"]'
    );

    button.disabled = true;

    const movie = {
        title: $("title").value.trim(),
        overview: $("overview").value.trim(),
        year: Number($("year").value),
        rating: Number($("rating").value),
        category: $("category").value.trim()
    };

    try {

        if (editingId !== null) {

            await api(
                `/movies/${editingId}`,
                "PUT",
                movie
            );

        } else {

            await api("/movies", "POST", movie);

        }

        $("movieEditor").hidden = true;
        editingId = null;

        await loadMovies();

        notify("Pelicula guardada correctamente.");

    } catch (error) {

        notify(error.message, true);

    } finally {

        button.disabled = false;

    }
});


// Eliminar pelicula
async function deleteMovie(id) {

    const confirmed = confirm(
        "Deseas eliminar esta pelicula?"
    );

    if (!confirmed) return;

    try {

        await api(`/movies/${id}`, "DELETE");

        await loadMovies();

        notify("Pelicula eliminada correctamente.");

    } catch (error) {

        notify(error.message, true);

    }
}
