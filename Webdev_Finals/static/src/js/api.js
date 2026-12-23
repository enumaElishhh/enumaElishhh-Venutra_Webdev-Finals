"use strict";

const API = (function () {

	const KEY = "alawabalo_token";

	async function request(method, url, data) {
		const headers = { "Content-Type": "application/json" };
		const token = sessionStorage.getItem(KEY);
		if (token) headers.Authorization = "Bearer " + token;

		const res = await fetch("/api" + url, { method, headers, body: data ? JSON.stringify(data) : undefined });
		const result = await res.json().catch(() => ({}));

		if (!res.ok) {
			const detail = Array.isArray(result.detail)
				? result.detail.map(d => d.loc[d.loc.length - 1] + ": " + d.msg).join(", ")
				: result.detail;
			const error = new Error(detail || "Something went wrong.");
			error.status = res.status;
			throw error;
		}
		return result;
	}

	return {
		request,
		hasToken: () => sessionStorage.getItem(KEY) !== null,
		saveToken: (token) => sessionStorage.setItem(KEY, token),
		logout: () => sessionStorage.removeItem(KEY)
	};
})();
