
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, options);

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(
      error?.detail || `API request failed: ${response.status}`,
    );
  }

  return response.json();
}

export async function uploadVideo(file: File): Promise<{
  message: string;
  video_id: string;
  filename: string;
  duration_seconds: number;
  processing_status: string;
}> {
  const formData = new FormData();
  formData.append("file", file);

  return apiRequest("/videos/upload", {
    method: "POST",
    body: formData,
  });
}
