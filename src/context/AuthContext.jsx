import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('token')))

  useEffect(() => {
    let active = true

    async function loadUser() {
      if (!token) {
        setUser(null)
        setLoading(false)
        return
      }

      setLoading(true)
      try {
        const me = await api.me()
        if (active) {
          setUser(me)
        }
      } catch {
        if (active) {
          localStorage.removeItem('token')
          setToken(null)
          setUser(null)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadUser()
    return () => {
      active = false
    }
  }, [token])

  const value = useMemo(() => {
    async function login(email, password) {
      setLoading(true)
      try {
        const result = await api.login({ email, password })
        localStorage.setItem('token', result.access_token)
        setToken(result.access_token)
        const me = await api.me()
        setUser(me)
        return result
      } finally {
        setLoading(false)
      }
    }

    async function register(name, email, password) {
      await api.register({ name, email, password })
      return login(email, password)
    }

    function logout() {
      localStorage.removeItem('token')
      setToken(null)
      setUser(null)
    }

    return {
      token,
      user,
      loading,
      isAuthenticated: Boolean(token && user),
      login,
      register,
      logout,
    }
  }, [token, user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// Shared hook lives with the provider for a small student demo app.
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}
