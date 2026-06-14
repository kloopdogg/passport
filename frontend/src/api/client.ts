const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api';

let authToken: string | null = null;

export function setAuthToken(token: string) {
  authToken = token;
}

export function clearAuthToken() {
  authToken = null;
}

async function fetchApi(
  path: string,
  options: RequestInit = {}
): Promise<Response> {
  const url = `${API_BASE}${path}`;
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (options.headers && typeof options.headers === 'object') {
    Object.assign(headers, options.headers);
  }

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  return response;
}

// Auth & Session
export async function getMe() {
  const response = await fetchApi('/me');
  if (!response.ok) throw new Error(`Failed to get current user: ${response.status}`);
  return response.json();
}

// Admin: Users
export async function listUsers() {
  const response = await fetchApi('/admin/users');
  if (!response.ok) throw new Error(`Failed to list users: ${response.status}`);
  return response.json();
}

export async function provisionUser(data: any) {
  const response = await fetchApi('/admin/users', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to provision user: ${response.status}`);
  return response.json();
}

export async function patchUser(userId: string, data: any) {
  const response = await fetchApi(`/admin/users/${userId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to patch user: ${response.status}`);
  return response.json();
}

// Admin: Categories
export async function listCategories() {
  const response = await fetchApi('/admin/categories');
  if (!response.ok) throw new Error(`Failed to list categories: ${response.status}`);
  return response.json();
}

export async function createCategory(data: any) {
  const response = await fetchApi('/admin/categories', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to create category: ${response.status}`);
  return response.json();
}

export async function patchCategory(categoryId: string, data: any) {
  const response = await fetchApi(`/admin/categories/${categoryId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to patch category: ${response.status}`);
  return response.json();
}

export async function deleteCategory(categoryId: string) {
  const response = await fetchApi(`/admin/categories/${categoryId}`, {
    method: 'DELETE',
  });
  if (!response.ok) throw new Error(`Failed to delete category: ${response.status}`);
  return response.ok;
}

// Admin: Stamps
export async function listStamps() {
  const response = await fetchApi('/admin/stamps');
  if (!response.ok) throw new Error(`Failed to list stamps: ${response.status}`);
  return response.json();
}

export async function createStamp(formData: FormData) {
  const response = await fetch(`${API_BASE}/admin/stamps`, {
    method: 'POST',
    headers: {
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    },
    body: formData,
  });
  if (!response.ok) throw new Error(`Failed to create stamp: ${response.status}`);
  return response.json();
}

export async function patchStamp(stampId: string, formData: FormData) {
  const response = await fetch(`${API_BASE}/admin/stamps/${stampId}`, {
    method: 'PATCH',
    headers: {
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    },
    body: formData,
  });
  if (!response.ok) throw new Error(`Failed to patch stamp: ${response.status}`);
  return response.json();
}

export async function deleteStamp(stampId: string) {
  const response = await fetchApi(`/admin/stamps/${stampId}`, {
    method: 'DELETE',
  });
  if (!response.ok) throw new Error(`Failed to delete stamp: ${response.status}`);
  return response.ok;
}

// Manager: Architects
export async function listArchitects() {
  const response = await fetchApi('/manager/architects');
  if (!response.ok) throw new Error(`Failed to list architects: ${response.status}`);
  return response.json();
}

export async function getArchitectPassport(architectId: string) {
  const response = await fetchApi(`/manager/architects/${architectId}/passport`);
  if (!response.ok) throw new Error(`Failed to get architect passport: ${response.status}`);
  return response.json();
}

export async function awardStamp(data: any) {
  const response = await fetchApi('/manager/awards', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to award stamp: ${response.status}`);
  return response.json();
}

export async function revokeStamp(awardId: string, data: any) {
  const response = await fetchApi(`/manager/awards/${awardId}`, {
    method: 'DELETE',
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`Failed to revoke stamp: ${response.status}`);
  return response.ok;
}

// Architect: Passport
export async function getOwnPassport() {
  const response = await fetchApi('/passport');
  if (!response.ok) throw new Error(`Failed to get passport: ${response.status}`);
  return response.json();
}

export async function downloadPassportCard() {
  const response = await fetchApi('/passport/card');
  if (!response.ok) throw new Error(`Failed to download card: ${response.status}`);
  return response.blob();
}

// Public
/** URL that serves a stamp definition's image (PNG) from blob storage. */
export function stampImageUrl(stampId: string): string {
  const baseUrl = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api';
  return `${baseUrl}/stamps/${stampId}/image`;
}

export async function listPublicStamps() {
  const response = await fetch(`${API_BASE}/stamps`);
  if (!response.ok) throw new Error(`Failed to list stamps: ${response.status}`);
  return response.json();
}
