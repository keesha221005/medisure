// The token lasts only for this browser tab.
export const getToken = () => sessionStorage.getItem('token')
export const setToken = (token) => sessionStorage.setItem('token', token)

export function logout() {
  sessionStorage.removeItem('token')
  window.location.reload()
}

export async function apiFetch(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { ...options.headers, Authorization: `Bearer ${getToken()}` },
  })
  if (response.status === 401) logout()
  return response
}
