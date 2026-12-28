
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

let csrfToken: string | null = null;

type LoginResponse = {
  message: string;
  admin: {
    id: string;
    username: string;
  };
  csrf_token: string;
};

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers);

  if (csrfToken && !["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-CSRF-Token", csrfToken);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    method,
    headers,
    credentials: "include",
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      error?.detail || `API request failed: ${response.status}`,
    );
  }

  return response.json() as Promise<T>;
}

export async function login(
  username: string,
  password: string,
): Promise<LoginResponse> {
  const result = await apiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, password }),
  });

  csrfToken = result.csrf_token;

  return result;
}

export async function logout(): Promise<void> {
  await apiRequest("/auth/logout", {
    method: "POST",
  });

  csrfToken = null;
}

export async function getCurrentAdmin(): Promise<{
  authenticated: boolean;
  admin: {
    id: string;
    username: string;
  };
}> {
  return apiRequest("/auth/me");
}

export async function refreshCsrfToken(): Promise<void> {
  const result = await apiRequest<{ csrf_token: string }>("/auth/csrf", {
    method: "GET",
  });

  csrfToken = result.csrf_token;
}

export async function uploadVideo(
  file: File,
  durationSeconds: number,
): Promise<{
  message: string;
  video_id: string;
  filename: string;
  duration_seconds: number;
  processing_status: string;
}> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("duration_seconds", durationSeconds.toString());

  return apiRequest("/videos/upload", {
    method: "POST",
    body: formData,
  });
}
