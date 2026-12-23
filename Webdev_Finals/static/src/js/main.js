"use strict";

(async function () {

	const body = document.body;
	const PAGE = body.dataset.page;
	const AUTH = body.dataset.auth || "any";
	const ROOT = body.dataset.root || "";

	let user = null;
	if (API.hasToken()) {
		try {
			user = await API.request("GET", "/me");
		} catch (e) {
			if (e.status === 401) API.logout();
		}
	}

	if (AUTH === "required" && !user) { location.replace(ROOT + "pages/login.html"); return; }
	if (AUTH === "guest" && user) { location.replace(ROOT + "pages/feed.html"); return; }

	const $ = (sel) => document.querySelector(sel);

	function el(tag, props, ...kids) {
		const n = document.createElement(tag);
		for (const [k, v] of Object.entries(props || {})) {
			if (k === "class") n.className = v;
			else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
			else n.setAttribute(k, v);
		}
		kids.flat().forEach(c => {
			if (c === null || c === undefined || c === false) return;
			n.append(c.nodeType ? c : document.createTextNode(c));
		});
		return n;
	}

	function showMessage(text, type) {
		const box = $("#message");
		if (!box) return alert(text);
		box.textContent = text;
		box.className = "message " + type;
		box.hidden = false;
	}

	function timeAgo(ts) {
		const s = Math.floor((Date.now() - ts) / 1000);
		if (s < 60) return "just now";
		if (s < 3600) return Math.floor(s / 60) + " min ago";
		if (s < 86400) return Math.floor(s / 3600) + " h ago";
		return Math.floor(s / 86400) + " d ago";
	}

	async function run(action) {
		try {
			await action();
		} catch (e) {
			if (e.status === 401 && user) {
				API.logout();
				location.href = ROOT + "pages/login.html";
				return;
			}
			showMessage(e.message, "error");
		}
	}

	function authorLink(username) {
		return el("a", { href: ROOT + "pages/profile.html?u=" + encodeURIComponent(username) }, "@" + username);
	}

	function renderChrome() {
		const links = el("nav", { id: "nav_links" });
		if (user) {
			links.append(
				el("a", { href: ROOT + "pages/feed.html" }, "Feed"),
				el("a", { href: ROOT + "pages/about.html" }, "About"),
				el("a", { href: ROOT + "pages/profile.html" }, "@" + user.username),
				el("a", { href: "#", onclick: (e) => { e.preventDefault(); API.logout(); location.href = ROOT + "index.html"; } }, "Log out")
			);
		} else {
			links.append(
				el("a", { href: ROOT + "pages/about.html" }, "About"),
				el("a", { class: "btn btn_outline", href: ROOT + "pages/login.html" }, "Log in"),
				el("a", { class: "btn btn_orange", href: ROOT + "pages/signup.html" }, "Sign up")
			);
		}
		$("#top_bar").replaceChildren(
			el("a", { id: "logo", href: ROOT + (user ? "pages/feed.html" : "index.html") }, "AlaWabalo"),
			links
		);

		$("#site_footer").replaceChildren(
			"AlaWabalo - a small community with no tracking. ",
			el("a", { href: ROOT + "pages/about.html" }, "About")
		);
	}

	function postCard(post, full, onChange) {
		const postUrl = ROOT + "pages/post.html?id=" + post.id;
		const title = full
			? el("h2", { class: "post_title" }, post.title)
			: el("a", { class: "post_title", href: postUrl }, post.title);

		const footer = el("div", { class: "post_footer" },
			el("a", { href: postUrl }, post.comment_count + " comments")
		);
		if (post.user_id === user.id) {
			footer.append(el("button", {
				class: "small_btn", type: "button",
				onclick: () => run(async () => {
					if (!confirm("Delete this post?")) return;
					await API.request("DELETE", "/posts/" + post.id);
					if (full) location.href = ROOT + "pages/feed.html"; else await onChange();
				})
			}, "Delete"));
		}

		return el("article", { class: "post_card" },
			el("div", { class: "post_main" },
				el("div", { class: "post_meta" },
					"#" + post.topic + " \u00B7 Posted by ", authorLink(post.username),
					" \u00B7 " + timeAgo(post.created)),
				title,
				post.body ? el("div", { class: "post_body" }, post.body) : null,
				footer
			)
		);
	}

	function drawPosts(container, posts, emptyText, onChange) {
		container.replaceChildren(...(posts.length
			? posts.map(p => postCard(p, false, onChange))
			: [el("p", { class: "muted center" }, emptyText)]));
	}

	const pages = {

		home() {
			if (!user) return;
			$("#hero .row").replaceChildren(
				el("a", { class: "btn btn_orange", href: "pages/feed.html" }, "Go to your feed")
			);
		},

		signup() {
			$("#signup_form").addEventListener("submit", (e) => {
				e.preventDefault();
				const password = $("#password").value;
				if (password !== $("#confirm").value) return showMessage("Passwords do not match.", "error");
				if (!$("#agree").checked) return showMessage("Please agree to the privacy terms.", "error");
				run(async () => {
					const res = await API.request("POST", "/signup", {
						username: $("#username").value.trim(),
						password: password,
						display_name: $("#display_name").value
					});
					API.saveToken(res.token);
					location.href = ROOT + "pages/feed.html";
				});
			});
		},

		login() {
			$("#login_form").addEventListener("submit", (e) => {
				e.preventDefault();
				run(async () => {
					const res = await API.request("POST", "/login", {
						username: $("#username").value.trim(),
						password: $("#password").value
					});
					API.saveToken(res.token);
					location.href = ROOT + "pages/feed.html";
				});
			});
		},

		feed() {
			async function render() {
				const posts = await API.request("GET", "/posts");
				drawPosts($("#post_list"), posts, "No posts here yet. Be the first!", render);
			}

			$("#post_form").addEventListener("submit", (e) => {
				e.preventDefault();
				run(async () => {
					await API.request("POST", "/posts", {
						topic: $("#post_topic").value,
						title: $("#post_title").value,
						body: $("#post_body").value
					});
					e.target.reset();
					await render();
				});
			});
			run(render);
		},

		post() {
			const id = new URLSearchParams(location.search).get("id");

			async function render() {
				const post = await API.request("GET", "/posts/" + encodeURIComponent(id));
				$("#post_detail").replaceChildren(postCard(post, true, render));

				const count = post.comments.length;
				$("#comment_count").textContent = count + (count === 1 ? " comment" : " comments");
				$("#comment_list").replaceChildren(...post.comments.map(c => el("div", { class: "comment" },
					el("div", { class: "post_meta" }, authorLink(c.username), " \u00B7 " + timeAgo(c.created)),
					el("div", { class: "post_body" }, c.text),
					c.user_id === user.id
						? el("button", { class: "small_btn", type: "button", onclick: () => run(async () => {
							await API.request("DELETE", "/comments/" + c.id);
							await render();
						}) }, "Delete")
						: null
				)));
			}

			$("#comment_form").addEventListener("submit", (e) => {
				e.preventDefault();
				run(async () => {
					await API.request("POST", "/posts/" + encodeURIComponent(id) + "/comments", { text: $("#comment_text").value });
					e.target.reset();
					await render();
				});
			});
			run(render);
		},

		profile() {
			const name = new URLSearchParams(location.search).get("u") || user.username;

			async function render() {
				const target = await API.request("GET", "/users/" + encodeURIComponent(name));
				$("#profile_avatar").textContent = target.display_name.charAt(0).toUpperCase();
				$("#profile_name").textContent = target.display_name;
				$("#profile_handle").textContent = "@" + target.username;
				$("#profile_joined").textContent =
					"Joined " + new Date(target.created).toLocaleDateString(undefined, { month: "long", year: "numeric" });
				drawPosts($("#profile_posts"), target.posts, "No posts yet.", render);
			}
			run(render);
		}
	};

	renderChrome();
	if (pages[PAGE]) pages[PAGE]();

})();
