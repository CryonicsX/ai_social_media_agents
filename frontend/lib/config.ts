// Environment-based configuration
const getApiConfig = () => {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || 
    (process.env.NODE_ENV === 'development' ? 'http://localhost:8000/api/v1' : '/api/v1')
  
  // WebSocket URL'ini API URL'den türet
  const getWebSocketUrl = (apiUrl: string) => {
    if (apiUrl.startsWith('http://')) {
      return apiUrl.replace('http://', 'ws://')
    } else if (apiUrl.startsWith('https://')) {
      return apiUrl.replace('https://', 'wss://')
    } else if (apiUrl.startsWith('/')) {
      // Relative URL için browser'dan al - sadece client-side'da
      if (typeof window !== 'undefined') {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
        return `${protocol}//${window.location.host}${apiUrl}`
      } else {
        // Server-side'da default olarak localhost kullan
        return `ws://localhost:8000${apiUrl}`
      }
    }
    return apiUrl
  }

  return {
    API_BASE_URL: baseUrl,
    WS_BASE_URL: getWebSocketUrl(baseUrl) + '/ws'
  }
}

export const config = getApiConfig() 