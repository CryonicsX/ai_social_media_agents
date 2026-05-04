import { config } from './config'

const API_BASE_URL = config.API_BASE_URL

export interface ApiResponse<T = any> {
  success: boolean
  data?: T
  message?: string
  error?: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: {
    id: string
    email: string
    username: string
    is_active: boolean
    created_at: string
  }
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
}

export interface DashboardData {
  stats: Array<{
    title: string
    value: number
    change: string
    trend: string
  }>
  activity_overview: Array<{
    month: string
    chat_messages: number
    social_posts: number
  }>
  recent_characters: Array<{
    name: string
    role: string
    message_count: number
    avatar_url: string | null
  }>
  recent_events: Array<{
    title: string
    description: string
    scheduled_time: string
    type: string
  }>
  recent_conversations: Array<{
    character_name: string
    last_message_time: string
    message_count: number
    character_id: string
  }>
  system_status: Array<{
    name: string
    status: string
  }>
  recent_behaviors: Array<{
    id: string
    character_id: string
    platform: string
    name: string
    status: string
    created_at: string
    updated_at: string
    last_run: any
    plan: {
      platform: string
      global_settings: any
      actions: Array<{
        type: string
        interval_minutes: number
        parameters: any
      }>
    }
  }>
}

class ApiClient {
  private getAuthHeaders(): HeadersInit {
    const token = localStorage.getItem('access_token')
    return {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` })
    }
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        headers: this.getAuthHeaders(),
        ...options
      })

      const data = await response.json()

      if (!response.ok) {
        return {
          success: false,
          error: data.detail || data.message || 'An error occurred'
        }
      }

      return {
        success: true,
        data
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Network error'
      }
    }
  }

  async login(credentials: LoginRequest): Promise<ApiResponse<LoginResponse>> {
    return this.request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials)
    })
  }

  async register(userData: RegisterRequest): Promise<ApiResponse<LoginResponse>> {
    return this.request<LoginResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData)
    })
  }

  async getDashboard(): Promise<ApiResponse<DashboardData>> {
    return this.request<DashboardData>('/dashboard')
  }

  async getCharacters(): Promise<ApiResponse<any[]>> {
    return this.request<any[]>('/characters')
  }

  async getCharacter(id: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/${id}/detailed`)
  }

  async createCharacter(characterData: any): Promise<ApiResponse<any>> {
    return this.request<any>('/characters', {
      method: 'POST',
      body: JSON.stringify(characterData)
    })
  }

  async getChatHistory(characterId: string): Promise<ApiResponse<any[]>> {
    return this.request<any[]>(`/characters/${characterId}/conversations`)
  }

  async getConversation(conversationId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/conversations/${conversationId}`)
  }

  async sendMessage(characterId: string, message: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/${characterId}/message`, {
      method: 'POST',
      body: JSON.stringify({ message })
    })
  }

  async getPlatforms(): Promise<ApiResponse<any[]>> {
    return this.request<any[]>('/social/platforms')
  }

  async connectCharacterToPlatform(
    characterId: string, 
    platform: string, 
    credentials: any
  ): Promise<ApiResponse<any>> {
    return this.request<any>(`/social/characters/${characterId}/connect`, {
      method: 'POST',
      body: JSON.stringify({
        platform,
        credentials
      })
    })
  }

  async getAllConversations(): Promise<ApiResponse<any[]>> {
    return this.request<any[]>('/characters/conversations')
  }

  async getConnectedPlatforms(): Promise<ApiResponse<any[]>> {
    return this.request<any[]>('/social/characters/connected')
  }

  async refreshPlatformConnection(characterId: string, platform: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/social/characters/${characterId}/${platform}/refresh`, {
      method: 'POST'
    })
  }

  async disconnectCharacterFromPlatform(characterId: string, platform: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/${characterId}/platforms/${platform}`, {
      method: 'DELETE'
    })
  }

  async getSocialStatsOverview(): Promise<ApiResponse<any>> {
    return this.request<any>('/social/stats/overview')
  }

  async getCharacterStats(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/social/characters/${characterId}/stats`)
  }

  async getPostingTimesStats(): Promise<ApiResponse<any>> {
    return this.request<any>('/social/stats/posting-times')
  }

  async getSocialPosts(params?: {
    character_id?: string
    platform?: string
    status?: string
    search?: string
    date_from?: string
    date_to?: string
    sort_by?: string
    sort_order?: string
    limit?: number
    offset?: number
  }): Promise<ApiResponse<any>> {
    const searchParams = new URLSearchParams()
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          searchParams.append(key, value.toString())
        }
      })
    }
    
    const queryString = searchParams.toString()
    return this.request<any>(`/social/posts${queryString ? `?${queryString}` : ''}`)
  }

  async getCharactersWithBehaviors(): Promise<ApiResponse<any>> {
    return this.request<any>('/behavior/characters/with-behaviors')
  }

  async getCharacterBehaviors(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors`)
  }

  async createBehavior(characterId: string, data: {
    platform: string
    behavior_prompt: string
  }): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/create`, {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  async startBehavior(characterId: string, behaviorId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}/start`, {
      method: 'POST'
    })
  }

  async stopBehavior(characterId: string, behaviorId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}/stop`, {
      method: 'POST'
    })
  }

  async deleteBehavior(characterId: string, behaviorId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}`, {
      method: 'DELETE'
    })
  }

  async editBehavior(characterId: string, behaviorId: string, data: {
    behavior_prompt: string
  }): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    })
  }

  async getBehaviorDetails(characterId: string, behaviorId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}`)
  }

  async getBehaviorPlan(characterId: string, behaviorId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/behavior/characters/${characterId}/behaviors/${behaviorId}`)
  }

  async getCharacterEvents(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/${characterId}/events`)
  }

  async clearCharacterEvents(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/characters/${characterId}/events`, {
      method: 'DELETE'
    })
  }

  async clearAllEvents(): Promise<ApiResponse<any>> {
    return this.request<any>('/characters/events/clear-all', {
      method: 'DELETE'
    })
  }

  // Growth API methods
  async getGrowthOverview(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/growth/overview/${characterId}`)
  }

  async getGrowthMetrics(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/growth/metrics/${characterId}`)
  }

  async getStrategicInsights(characterId: string, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>('/growth/strategic-insights', {
      method: 'POST',
      body: JSON.stringify({ character_id: characterId, days })
    })
  }

  async getEmotionalPatterns(characterId: string, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>('/growth/emotional-patterns', {
      method: 'POST',
      body: JSON.stringify({ character_id: characterId, days })
    })
  }

  async getRelationships(characterId: string, otherPartyId?: string): Promise<ApiResponse<any>> {
    const body: any = { character_id: characterId }
    if (otherPartyId) {
      body.other_party_id = otherPartyId
    }
    return this.request<any>('/growth/relationships', {
      method: 'POST',
      body: JSON.stringify(body)
    })
  }

  async getHabits(characterId: string, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>('/growth/habits', {
      method: 'POST',
      body: JSON.stringify({ character_id: characterId, days })
    })
  }

  async getBeliefs(characterId: string, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>('/growth/beliefs', {
      method: 'POST',
      body: JSON.stringify({ character_id: characterId, days })
    })
  }

  async getGrowthTimeline(characterId: string, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>(`/growth/growth-timeline/${characterId}?days=${days}`)
  }

  // Goals API methods - Updated to match GOAL_API_DOCS.md
  async getCurrentGoals(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/goals/current/${characterId}`)
  }

  async createGoal(characterId: string, goalData: {
    platform: string
    goal_prompt: string
    priority?: 'low' | 'medium' | 'high' | 'urgent'
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/set', {
      method: 'POST',
      body: JSON.stringify({
        character_id: characterId,
        ...goalData
      })
    })
  }

  async changeGoal(goalData: {
    character_id: string
    platform: string
    new_goal_prompt: string
    priority?: 'low' | 'medium' | 'high' | 'urgent'
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/change', {
      method: 'POST',
      body: JSON.stringify(goalData)
    })
  }

  async getActiveGoals(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/goals/active/${characterId}`)
  }

  async getAllGoals(): Promise<ApiResponse<any>> {
    // Get active goals for all characters
    const charactersResponse = await this.getCharacters()
    if (!charactersResponse.success) {
      return { success: false, error: 'Failed to fetch characters' }
    }

    const allGoals: any[] = []
    for (const character of charactersResponse.data || []) {
      const goalsResponse = await this.getActiveGoals(character.id)
      if (goalsResponse.success && goalsResponse.data?.active_goals) {
        const goalsWithCharacter = goalsResponse.data.active_goals.map((goal: any) => ({
          ...goal,
          character: {
            id: character.id,
            name: character.name,
            avatar: character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`
          }
        }))
        allGoals.push(...goalsWithCharacter)
      }
    }

    return {
      success: true,
      data: {
        goals: allGoals,
        total: allGoals.length
      }
    }
  }

  async setQuickConversionGoal(goalData: {
    character_id: string
    product_name: string
    target_conversions: number
    duration_days: number
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/quick/conversion', {
      method: 'POST',
      body: JSON.stringify(goalData)
    })
  }

  async setQuickDamageControlGoal(goalData: {
    character_id: string
    negative_keywords: string[]
    duration_days: number
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/quick/damage-control', {
      method: 'POST',
      body: JSON.stringify(goalData)
    })
  }

  async getGoalContext(characterId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/goals/context/${characterId}`)
  }

  async previewGoal(goalData: {
    character_id: string
    platform: string
    goal_prompt: string
    priority?: 'low' | 'medium' | 'high' | 'urgent'
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/preview', {
      method: 'POST',
      body: JSON.stringify(goalData)
    })
  }

  async getGoalExamples(): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/examples')
  }

  async updateGoal(characterId: string, goalId: string, goalData: {
    goal_prompt: string
    priority?: 'low' | 'medium' | 'high' | 'urgent'
  }): Promise<ApiResponse<any>> {
    return this.changeGoal({
      character_id: characterId,
      platform: 'twitter', // Default platform - should be passed from UI
      new_goal_prompt: goalData.goal_prompt,
      priority: goalData.priority
    })
  }

  async deleteGoal(characterId: string, goalId: string): Promise<ApiResponse<any>> {
    // The API doesn't have a specific delete endpoint, so we'll simulate by creating an empty/inactive goal
    return { success: false, error: 'Delete goal not implemented in API' }
  }

  async pauseGoal(characterId: string, goalId?: string): Promise<ApiResponse<any>> {
    const body: any = { character_id: characterId }
    if (goalId) {
      body.goal_id = goalId
    }
    return this.request<any>('/goals/pause', {
      method: 'POST',
      body: JSON.stringify(body)
    })
  }

  async resumeGoal(characterId: string, goalId: string): Promise<ApiResponse<any>> {
    return this.request<any>('/goals/resume', {
      method: 'POST',
      body: JSON.stringify({
        character_id: characterId,
        goal_id: goalId
      })
    })
  }

  async stopGoal(characterId: string, goalId: string, reason?: string): Promise<ApiResponse<any>> {
    const body: any = {
      character_id: characterId,
      goal_id: goalId
    }
    if (reason) {
      body.reason = reason
    }
    return this.request<any>('/goals/stop', {
      method: 'POST',
      body: JSON.stringify(body)
    })
  }

  async activateGoal(characterId: string, goalId: string): Promise<ApiResponse<any>> {
    return this.resumeGoal(characterId, goalId)
  }

  async deleteCharacter(characterId: string): Promise<ApiResponse<void>> {
    return this.request<void>(`/characters/${characterId}`, {
      method: 'DELETE'
    })
  }
}

export const api = new ApiClient()