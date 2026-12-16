import { reactive, computed } from 'vue'

const TOKEN_KEY = 'fr_token'
const USER_KEY = 'fr_user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch (e) {
    return null
  }
}

const state = reactive({
  token: localStorage.getItem(TOKEN_KEY) || '',
  user: readUser()
})

export function setSession(token, user) {
  state.token = token
  state.user = user
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function setUser(user) {
  state.user = user
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession() {
  state.token = ''
  state.user = null
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function useAuth() {
  return {
    state,
    isLoggedIn: computed(() => Boolean(state.token && state.user)),
    isAdmin: computed(() => state.user?.role === 'admin'),
    displayName: computed(() => state.user?.nickname || state.user?.username || '')
  }
}
