"use client"

import { BarChart3, Brain, MessageSquare, Plus, Share2, Users, Twitter } from "lucide-react"
import Link from "next/link"
import { useEffect, useState } from "react"

import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { CharacterActivityChart } from "@/components/character-activity-chart"
import { DashboardHeader } from "@/components/dashboard-header"
import { api, DashboardData } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { useWebSocket } from "@/contexts/websocket-context"
import { Skeleton } from "@/components/ui/skeleton"

const getPlatformIcon = (platform: string) => {
  switch (platform.toLowerCase()) {
    case 'twitter':
      return <Twitter className="h-3 w-3" />
    default:
      return null
  }
}

const renderPlatformLogos = (platforms: string[] | undefined) => {
  if (!platforms || platforms.length === 0) return null
  
  return (
    <div className="flex items-center gap-1">
      {platforms.map((platform, index) => (
        <Badge key={index} variant="outline" className="h-5 px-1 py-0">
          <div className="flex items-center gap-1">
            {getPlatformIcon(platform)}
          </div>
        </Badge>
      ))}
    </div>
  )
}

export default function DashboardPage() {
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null)
  const [recentPosts, setRecentPosts] = useState<any[]>([])
  const [allCharacters, setAllCharacters] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { isAuthenticated } = useAuth()
  const { events, characters } = useWebSocket()

  // Function to get character name from ID
  const getCharacterName = (characterId: string) => {
    const character = allCharacters.find(c => c.id === characterId)
    return character ? character.name : 'Unknown Character'
  }

  // Function to fetch dashboard data
  const fetchDashboardData = async (isInitialLoad = false) => {
    if (!isAuthenticated) {
      if (isInitialLoad) setIsLoading(false)
      return
    }

    try {
      const [dashboardResponse, postsResponse, charactersResponse] = await Promise.all([
        api.getDashboard(),
        api.getSocialPosts({ limit: 10, sort_by: 'created_at', sort_order: 'desc' }),
        api.getCharacters()
      ])

      if (dashboardResponse.success && dashboardResponse.data) {
        setDashboardData(dashboardResponse.data)
      } else {
        setError(dashboardResponse.error || 'Failed to load dashboard data')
      }

      if (charactersResponse.success && charactersResponse.data) {
        setAllCharacters(charactersResponse.data)
      }

      if (postsResponse.success && postsResponse.data) {
        setRecentPosts(postsResponse.data.posts || [])
      }

      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      if (isInitialLoad) setIsLoading(false)
    }
  }

  // Load dashboard data on component mount
  useEffect(() => {
    fetchDashboardData(true)
  }, [isAuthenticated])

  // Auto-refresh dashboard every 15 seconds
  useEffect(() => {
    if (!isAuthenticated) return

    const interval = setInterval(() => {
      fetchDashboardData()
    }, 15000)

    return () => clearInterval(interval)
  }, [isAuthenticated])

  if (isLoading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Dashboard" }
          ]}
        >
          <Button asChild variant="outline" size="sm" className="h-8 gap-1">
            <Link href="/characters/create">
              <Plus className="h-4 w-4" />
              <span className="hidden sm:inline">New Character</span>
              <span className="sm:hidden">New</span>
            </Link>
          </Button>
        </DashboardHeader>

        <div className="flex-1 space-y-4 md:space-y-6 p-4 md:p-6">
          <div className="grid gap-3 sm:gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
            {[...Array(4)].map((_, i) => (
              <Card key={i}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <Skeleton className="h-4 w-24" />
                  <Skeleton className="h-4 w-4 rounded" />
                </CardHeader>
                <CardContent>
                  <Skeleton className="h-8 w-16 mb-2" />
                  <Skeleton className="h-3 w-32" />
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Dashboard" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <Card>
            <CardContent className="pt-6">
              <div className="text-center text-red-600 dark:text-red-400">
                {error}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Dashboard" }
        ]}
      >
        <Button asChild variant="outline" size="sm" className="h-8 gap-1">
          <Link href="/characters/create">
            <Plus className="h-4 w-4" />
            <span className="hidden sm:inline">New Character</span>
            <span className="sm:hidden">New</span>
          </Link>
        </Button>
      </DashboardHeader>

      <div className="flex-1 space-y-4 md:space-y-6 p-4 md:p-6">
        <div className="grid gap-3 sm:gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
          {dashboardData?.stats && dashboardData.stats.length >= 4 ? (
            dashboardData.stats.map((stat, index) => {
              const icons = [Users, MessageSquare, Share2, Brain]
              const Icon = icons[index] || Users
              
              return (
                <Card key={stat.title}>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">{stat.title}</CardTitle>
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stat.value}</div>
                    <p className="text-xs text-muted-foreground">{stat.change}</p>
                  </CardContent>
                </Card>
              )
            })
          ) : (
            // Fallback with default structure
            [
              { title: "Total Characters", icon: Users, value: 0 },
              { title: "Active Conversations", icon: MessageSquare, value: 0 },
              { title: "Social Media Posts", icon: Share2, value: 0 },
              { title: "Knowledge Items", icon: Brain, value: 0 }
            ].map((item) => (
              <Card key={item.title}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">{item.title}</CardTitle>
                  <item.icon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{item.value}</div>
                  <p className="text-xs text-muted-foreground">No data available</p>
                </CardContent>
              </Card>
            ))
          )}
        </div>

        <div className="grid gap-4 grid-cols-1 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Activity Overview</CardTitle>
              <CardDescription>Character activity across all platforms</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-[250px] md:h-[300px] w-full">
                <CharacterActivityChart data={dashboardData?.activity_overview} />
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Recent Characters</CardTitle>
              <CardDescription>Your most recently active characters</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {dashboardData?.recent_characters && dashboardData.recent_characters.length > 0 ? (
                  dashboardData.recent_characters.slice(0, 3).map((character, index) => {
                    // Find the full character data to get social platforms
                    const fullCharacter = allCharacters.find(c => c.name === character.name)
                    
                    return (
                      <div key={`${character.name}-${index}`} className="flex items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 overflow-hidden">
                          <img 
                            src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`} 
                            alt={character.name}
                            className="h-10 w-10 rounded-full object-cover"
                          />
                        </div>
                        <div className="flex-1 min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="text-sm font-medium leading-none">{character.name}</p>
                            {renderPlatformLogos(fullCharacter?.social_platforms)}
                          </div>
                          <p className="text-sm text-muted-foreground">{character.role}</p>
                        </div>
                        <div className="flex items-center gap-1">
                          <MessageSquare className="h-4 w-4 text-muted-foreground" />
                          <span className="text-sm text-muted-foreground">
                            {character.message_count}
                          </span>
                        </div>
                      </div>
                    )
                  })
                ) : (
                  <div className="text-center py-4">
                    <p className="text-sm text-muted-foreground">No characters yet</p>
                    <Button asChild variant="outline" size="sm" className="mt-2">
                      <Link href="/characters/create">Create your first character</Link>
                    </Button>
                  </div>
                )}
              </div>
            </CardContent>
            <CardFooter>
              <Button asChild variant="outline" className="w-full">
                <Link href="/characters">
                  <BarChart3 className="mr-2 h-4 w-4" />
                  View All Characters
                </Link>
              </Button>
            </CardFooter>
          </Card>
        </div>

        <div className="grid gap-4 grid-cols-1 md:grid-cols-2 xl:grid-cols-3">
          <Card>
            <CardHeader>
              <CardTitle>Recent Events</CardTitle>
              <CardDescription>Latest behavior monitoring events</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {events && events.length > 0 ? (
                  events.slice(0, 5).map((event, index) => {
                    const getCharacterName = (characterId: string) => {
                      const character = characters.find(c => c.id === characterId)
                      return character ? character.name : 'Unknown Character'
                    }

                    const getEventIcon = (eventType: string) => {
                      if (eventType.includes('error') || eventType.includes('failed')) {
                        return 'bg-red-100 text-red-500 dark:bg-red-900 dark:text-red-300'
                      } else if (eventType.includes('warning')) {
                        return 'bg-yellow-100 text-yellow-500 dark:bg-yellow-900 dark:text-yellow-300'
                      } else {
                        return 'bg-blue-100 text-blue-500 dark:bg-blue-900 dark:text-blue-300'
                      }
                    }

                    return (
                      <div key={`${event.id}-${index}`} className="flex items-start gap-3">
                        <div className="flex-1 space-y-1">
                          <p className="text-sm font-medium leading-none break-words">
                            {getCharacterName(event.character_id)} - {event.event_type.replace(/_/g, ' ')}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {new Date(event.timestamp).toLocaleString()}
                          </p>
                        </div>
                        <div className={`flex h-8 w-8 items-center justify-center rounded-full ${getEventIcon(event.event_type)}`}>
                          <Brain className="h-4 w-4" />
                        </div>
                      </div>
                    )
                  })
                ) : (
                  <div className="text-center py-4">
                    <p className="text-sm text-muted-foreground">No recent events</p>
                  </div>
                )}
              </div>
            </CardContent>
            <CardFooter>
              <Button asChild variant="outline" className="w-full">
                <Link href="/behavior/monitoring">
                  <BarChart3 className="mr-2 h-4 w-4" />
                  View All Events
                </Link>
              </Button>
            </CardFooter>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Posts</CardTitle>
              <CardDescription>Latest social media posts</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {recentPosts && recentPosts.length > 0 ? (
                  recentPosts.slice(0, 5).map((post, index) => {
                    const getStatusColor = (status: string) => {
                      switch (status?.toLowerCase()) {
                        case 'published':
                          return 'bg-green-100 text-green-800'
                        case 'scheduled':
                          return 'bg-blue-100 text-blue-800'
                        case 'draft':
                          return 'bg-gray-100 text-gray-800'
                        case 'failed':
                          return 'bg-red-100 text-red-800'
                        default:
                          return 'bg-gray-100 text-gray-800'
                      }
                    }

                    const getPlatformIcon = (platform: string) => {
                      switch (platform?.toLowerCase()) {
                        case 'twitter':
                        case 'x':
                          return <Twitter className="h-4 w-4" />
                        default:
                          return <Share2 className="h-4 w-4" />
                      }
                    }

                    return (
                      <div key={`${post.id}-${index}`} className="flex items-start gap-3">
                        <div className="flex-1 space-y-1">
                          <p className="text-sm font-medium leading-none line-clamp-2 break-words">
                            {post.content || 'No content'}
                          </p>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs text-muted-foreground">
                              {post.character_id ? getCharacterName(post.character_id) : 'Unknown'} •
                            </span>
                            <span className={`text-xs px-2 py-1 rounded-full ${getStatusColor(post.status)}`}>
                              {post.status || 'unknown'}
                            </span>
                          </div>
                          <p className="text-xs text-muted-foreground">
                            {post.created_at ? new Date(post.created_at).toLocaleString() : 'Unknown time'}
                          </p>
                        </div>
                        <div className="flex-shrink-0 flex h-8 w-8 items-center justify-center rounded-full bg-muted">
                          {getPlatformIcon(post.platform)}
                        </div>
                      </div>
                    )
                  })
                ) : (
                  <div className="text-center py-4">
                    <p className="text-sm text-muted-foreground">No recent posts</p>
                  </div>
                )}
              </div>
            </CardContent>
            <CardFooter>
              <Button asChild variant="outline" className="w-full">
                <Link href="/social/content">
                  <Share2 className="mr-2 h-4 w-4" />
                  View All Posts
                </Link>
              </Button>
            </CardFooter>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Behaviors</CardTitle>
              <CardDescription>Latest behavior configurations</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {dashboardData?.recent_behaviors && dashboardData.recent_behaviors.length > 0 ? (
                  dashboardData.recent_behaviors.slice(0, 5).map((behavior, index) => {
                    const getStatusColor = (status: string) => {
                      switch (status.toLowerCase()) {
                        case 'active':
                          return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300'
                        case 'inactive':
                          return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300'
                        case 'paused':
                          return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300'
                        default:
                          return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300'
                      }
                    }

                    const getPlatformIcon = (platform: string) => {
                      switch (platform.toLowerCase()) {
                        case 'twitter':
                          return <Twitter className="h-4 w-4" />
                        default:
                          return <Share2 className="h-4 w-4" />
                      }
                    }

                    const getCharacterName = (characterId: string) => {
                      const character = allCharacters.find(c => c.id === characterId)
                      return character ? character.name : 'Unknown Character'
                    }
                    
                    return (
                      <div key={`${behavior.id}-${index}`} className="flex items-center gap-3">
                        <div className="flex-shrink-0 flex h-8 w-8 items-center justify-center rounded-full bg-muted">
                          {getPlatformIcon(behavior.platform)}
                        </div>
                        <div className="flex-1 min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="text-sm font-medium">{behavior.name}</p>
                            <Badge variant="outline" className={`text-xs ${getStatusColor(behavior.status)}`}>
                              {behavior.status}
                            </Badge>
                          </div>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <span>{getCharacterName(behavior.character_id)}</span>
                            <span>•</span>
                            <span>{behavior.plan?.actions?.length || 0} actions</span>
                            <span>•</span>
                            <span className="capitalize">{behavior.platform}</span>
                          </div>
                          <p className="text-xs text-muted-foreground">
                            Created {new Date(behavior.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                    )
                  })
                ) : (
                  <div className="text-center py-4">
                    <p className="text-sm text-muted-foreground">No recent behaviors</p>
                    <Button asChild variant="outline" size="sm" className="mt-2">
                      <Link href="/behavior/plans">Create Behavior</Link>
                    </Button>
                  </div>
                )}
              </div>
            </CardContent>
            <CardFooter>
              <Button asChild variant="outline" className="w-full">
                <Link href="/behavior/plans">
                  <Brain className="mr-2 h-4 w-4" />
                  View All Behaviors
                </Link>
              </Button>
            </CardFooter>
          </Card>
        </div>
      </div>
    </div>
  )
}
