"use client"

import { useState, useEffect } from "react"
import {
  Calendar,
  Edit,
  ExternalLink,
  Filter,
  Heart,
  ImageIcon,
  MessageCircle,
  MoreHorizontal,
  Plus,
  Repeat,
  Search,
  Trash2,
  Twitter,
} from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "@/hooks/use-toast"

interface Post {
  id: string
  character_id: string
  character_name: string
  platform: string
  content: string
  media_paths: string[]
  created_at: string
  published_at: string | null
  scheduled_for: string | null
  status: string
  platform_post_id: string | null
  url: string | null
  metrics: {
    likes: number
    shares: number
    comments: number
    views: number
    total_engagement: number
    engagement_rate: number
  }
  has_media: boolean
  media_count: number
  content_length: number
  hashtags: string[]
  mentions: string[]
  is_retweet: boolean
  is_reply: boolean
  reply_to_id: string | null
  thread_id: string | null
}

interface PostsResponse {
  posts: Post[]
  total_count: number
  filtered_count: number
  pagination: {
    limit: number
    offset: number
    has_more: boolean
    total_pages: number
    current_page: number
  }
  filters: {
    character_id: string | null
    platform: string | null
    status: string | null
    search: string | null
    date_from: string | null
    date_to: string | null
    sort_by: string
    sort_order: string
  }
  summary: {
    total_posts: number
    published_posts: number
    scheduled_posts: number
    draft_posts: number
    failed_posts: number
    total_engagement: number
    avg_engagement: number
    platforms: string[]
    characters: string[]
  }
}

export default function SocialContentPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [selectedPlatform, setSelectedPlatform] = useState<string>("all")
  const [selectedStatus, setSelectedStatus] = useState<string>("all")
  const [activeTab, setActiveTab] = useState("published")
  const [posts, setPosts] = useState<Post[]>([])
  const [postsResponse, setPostsResponse] = useState<PostsResponse | null>(null)
  const [characters, setCharacters] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { isAuthenticated } = useAuth()

  const fetchPosts = async () => {
    if (!isAuthenticated) {
      setIsLoading(false)
      return
    }

    try {
      setIsLoading(true)
      
      const params: any = {
        sort_by: 'published_at',
        sort_order: 'desc',
        limit: 50
      }
      
      if (searchQuery) params.search = searchQuery
      if (selectedPlatform !== 'all') params.platform = selectedPlatform
      if (activeTab !== 'all') params.status = activeTab
      
      console.log('API Request params:', params)
      console.log('Selected character:', selectedCharacter)
      
      let postsResponse: any
      const charactersResponse = await api.getCharacters()
      
      if (selectedCharacter === 'all') {
        // For "All Characters", get posts for each character and combine them
        if (charactersResponse.success && charactersResponse.data?.length > 0) {
          const allPosts: any[] = []
          let totalEngagement = 0
          let totalPosts = 0
          let publishedPosts = 0
          let scheduledPosts = 0
          let draftPosts = 0
          let failedPosts = 0
          
          // Get posts for each character in parallel
          const characterRequests = charactersResponse.data.map(character => {
            const charParams = { ...params, character_id: character.id }
            return api.getSocialPosts(charParams)
          })
          
          const characterResponses = await Promise.all(characterRequests)
          
          characterResponses.forEach(charResponse => {
            if (charResponse.success && charResponse.data?.posts && Array.isArray(charResponse.data.posts)) {
              allPosts.push(...charResponse.data.posts)
              
              // Aggregate summary data
              if (charResponse.data.summary) {
                totalEngagement += charResponse.data.summary.total_engagement || 0
                totalPosts += charResponse.data.summary.total_posts || 0
                publishedPosts += charResponse.data.summary.published_posts || 0
                scheduledPosts += charResponse.data.summary.scheduled_posts || 0
                draftPosts += charResponse.data.summary.draft_posts || 0
                failedPosts += charResponse.data.summary.failed_posts || 0
              }
            }
          })
          
          // Sort posts by published_at desc
          allPosts.sort((a, b) => {
            const dateA = new Date(a.published_at || a.created_at).getTime()
            const dateB = new Date(b.published_at || b.created_at).getTime()
            return dateB - dateA
          })
          
          // Create combined response
          postsResponse = {
            success: true,
            data: {
              posts: allPosts,
              total_count: allPosts.length,
              filtered_count: allPosts.length,
              pagination: {
                limit: params.limit || 50,
                offset: 0,
                has_more: false,
                total_pages: 1,
                current_page: 1
              },
              filters: {
                character_id: null,
                platform: params.platform || null,
                status: params.status || null,
                search: params.search || null,
                date_from: null,
                date_to: null,
                sort_by: params.sort_by || 'published_at',
                sort_order: params.sort_order || 'desc'
              },
              summary: {
                total_posts: totalPosts,
                published_posts: publishedPosts,
                scheduled_posts: scheduledPosts,
                draft_posts: draftPosts,
                failed_posts: failedPosts,
                total_engagement: totalEngagement,
                avg_engagement: totalPosts > 0 ? totalEngagement / totalPosts : 0,
                platforms: [...new Set(allPosts.map(p => p.platform).filter(Boolean))],
                characters: [...new Set(allPosts.map(p => p.character_name).filter(Boolean))]
              }
            }
          }
        } else {
          // No characters found
          postsResponse = {
            success: true,
            data: {
              posts: [],
              total_count: 0,
              filtered_count: 0,
              pagination: { limit: 50, offset: 0, has_more: false, total_pages: 0, current_page: 1 },
              filters: {},
              summary: { total_posts: 0, published_posts: 0, scheduled_posts: 0, draft_posts: 0, failed_posts: 0, total_engagement: 0, avg_engagement: 0, platforms: [], characters: [] }
            }
          }
        }
      } else {
        // For specific character, use existing logic
        params.character_id = selectedCharacter
        postsResponse = await api.getSocialPosts(params)
      }
      
      console.log('Posts Response:', postsResponse)
      console.log('Characters Response:', charactersResponse)
      
      if (postsResponse.success && postsResponse.data) {
        setPostsResponse(postsResponse.data)
        setPosts(postsResponse.data.posts || [])
      } else {
        setError(postsResponse.error || 'Failed to load posts')
      }
      
      if (charactersResponse.success) {
        setCharacters(charactersResponse.data || [])
      }
      
    } catch (err) {
      console.error('Error fetching posts:', err)
      setError(err instanceof Error ? err.message : 'An error occurred')
      toast({
        title: "Error",
        description: "Failed to load posts",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchPosts()
  }, [isAuthenticated, searchQuery, selectedCharacter, selectedPlatform, activeTab])

  const getCharacterInfo = (characterId: string) => {
    const character = characters.find(c => c.id === characterId)
    return {
      name: character?.name || 'Unknown Character',
      avatar: character?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${encodeURIComponent(character?.name || 'Unknown')}`
    }
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform.toLowerCase()) {
      case 'twitter':
        return <Twitter className="h-3 w-3" />
      default:
        return <Twitter className="h-3 w-3" />
    }
  }

  const getStatusBadge = (post: Post) => {
    switch (post.status) {
      case 'published':
        return null
      case 'scheduled':
        return (
          <Badge variant="secondary">
            Scheduled for {post.scheduled_for ? new Date(post.scheduled_for).toLocaleString() : 'Unknown'}
          </Badge>
        )
      case 'draft':
        return <Badge variant="outline">Draft</Badge>
      case 'failed':
        return <Badge variant="destructive">Failed</Badge>
      default:
        return <Badge variant="outline">{post.status}</Badge>
    }
  }

  if (error) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Social Media", href: "/social" },
            { title: "Content" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="flex flex-col items-center justify-center h-64">
            <h3 className="text-lg font-medium">Failed to load posts</h3>
            <p className="text-sm text-muted-foreground mt-2">{error}</p>
            <Button onClick={fetchPosts} className="mt-4">
              Try Again
            </Button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Social Media", href: "/social" },
          { title: "Content" }
        ]}
      >
        <Button asChild variant="outline" size="sm" className="h-8 gap-1">
          <Link href="/social/calendar">
            <Calendar className="h-4 w-4" />
            <span>Schedule</span>
          </Link>
        </Button>
        <Button asChild size="sm" className="h-8 gap-1">
          <Link href="/social/create-post">
            <Plus className="h-4 w-4" />
            <span>Create Post</span>
          </Link>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          {postsResponse?.summary && (
            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div className="rounded-lg border p-3">
                <div className="text-sm font-medium text-muted-foreground">Total Posts</div>
                <div className="text-2xl font-bold">{postsResponse.summary.total_posts}</div>
              </div>
              <div className="rounded-lg border p-3">
                <div className="text-sm font-medium text-muted-foreground">Published</div>
                <div className="text-2xl font-bold">{postsResponse.summary.published_posts}</div>
              </div>
              <div className="rounded-lg border p-3">
                <div className="text-sm font-medium text-muted-foreground">Scheduled</div>
                <div className="text-2xl font-bold">{postsResponse.summary.scheduled_posts}</div>
              </div>
              <div className="rounded-lg border p-3">
                <div className="text-sm font-medium text-muted-foreground">Total Engagement</div>
                <div className="text-2xl font-bold">{postsResponse.summary.total_engagement.toLocaleString()}</div>
              </div>
            </div>
          )}

          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
              <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full sm:w-auto">
                <TabsList>
                  <TabsTrigger value="published">Published</TabsTrigger>
                  <TabsTrigger value="scheduled">Scheduled</TabsTrigger>
                  <TabsTrigger value="draft">Drafts</TabsTrigger>
                  <TabsTrigger value="all">All</TabsTrigger>
                </TabsList>
              </Tabs>
              <div className="flex flex-1 flex-col gap-2 sm:flex-row">
                <div className="relative flex-1">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Search posts..."
                    className="pl-8"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
                <div className="flex gap-2">
                  <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                    <SelectTrigger className="w-full sm:w-[150px]">
                      <SelectValue placeholder="All Characters" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Characters</SelectItem>
                      {(characters || []).map((character) => (
                        <SelectItem key={character.id} value={character.id}>
                          {character.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Select value={selectedPlatform} onValueChange={setSelectedPlatform}>
                    <SelectTrigger className="w-full sm:w-[150px]">
                      <SelectValue placeholder="All Platforms" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Platforms</SelectItem>
                      <SelectItem value="twitter">Twitter</SelectItem>
                      <SelectItem value="instagram">Instagram</SelectItem>
                    </SelectContent>
                  </Select>
                  <Button variant="outline" size="sm" className="h-9 gap-1">
                    <Filter className="h-4 w-4" />
                    <span>Filter</span>
                  </Button>
                </div>
              </div>
            </div>

            {isLoading ? (
              <div className="grid gap-6">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Card key={i}>
                    <CardHeader className="flex flex-row items-start gap-4 space-y-0 pb-2">
                      <Skeleton className="h-10 w-10 rounded-full" />
                      <div className="flex-1 space-y-2">
                        <div className="flex items-center gap-2">
                          <Skeleton className="h-4 w-24" />
                          <Skeleton className="h-5 w-16" />
                        </div>
                        <Skeleton className="h-3 w-32" />
                      </div>
                      <Skeleton className="h-8 w-8" />
                    </CardHeader>
                    <CardContent>
                      <Skeleton className="h-16 w-full" />
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : posts.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                  {activeTab === "published" ? (
                    <Twitter className="h-6 w-6 text-primary" />
                  ) : activeTab === "scheduled" ? (
                    <Calendar className="h-6 w-6 text-primary" />
                  ) : activeTab === "draft" ? (
                    <Edit className="h-6 w-6 text-primary" />
                  ) : (
                    <ImageIcon className="h-6 w-6 text-primary" />
                  )}
                </div>
                <h3 className="mt-4 text-lg font-medium">No {activeTab} posts found</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  {searchQuery || selectedCharacter !== "all" || selectedPlatform !== "all"
                    ? "Try adjusting your filters"
                    : activeTab === "published"
                      ? "You haven't published any posts yet"
                      : activeTab === "scheduled"
                        ? "You don't have any scheduled posts"
                        : activeTab === "draft"
                          ? "You don't have any draft posts"
                          : "You don't have any posts yet"}
                </p>
                <Button asChild className="mt-4">
                  <Link href="/social/create-post">
                    <Plus className="mr-2 h-4 w-4" />
                    Create Post
                  </Link>
                </Button>
              </div>
            ) : (
              <div className="grid gap-6">
                {posts.map((post) => {
                  const characterInfo = getCharacterInfo(post.character_id)
                  return (
                    <Card key={post.id}>
                      <CardHeader className="flex flex-row items-start gap-4 space-y-0 pb-2">
                        <Avatar className="h-10 w-10">
                          <AvatarImage src={characterInfo.avatar} alt={characterInfo.name} />
                          <AvatarFallback>{characterInfo.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                        </Avatar>
                        <div className="flex-1 space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold">{characterInfo.name}</span>
                            <Badge variant="outline" className="flex items-center gap-1">
                              {getPlatformIcon(post.platform)}
                              <span>{post.platform.charAt(0).toUpperCase() + post.platform.slice(1)}</span>
                            </Badge>
                            {getStatusBadge(post)}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {post.published_at
                              ? `Published on ${new Date(post.published_at).toLocaleString()}`
                              : post.status === "scheduled"
                                ? `Scheduled for ${post.scheduled_for ? new Date(post.scheduled_for).toLocaleString() : 'Unknown'}`
                                : post.status === "draft"
                                  ? "Draft"
                                  : `Created on ${new Date(post.created_at).toLocaleString()}`}
                          </div>
                        </div>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon" className="h-8 w-8">
                            <MoreHorizontal className="h-4 w-4" />
                            <span className="sr-only">More options</span>
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          {post.status === "published" ? (
                            <>
                              {post.url && (
                                <DropdownMenuItem asChild>
                                  <a href={post.url} target="_blank" rel="noopener noreferrer" className="flex items-center">
                                    <ExternalLink className="mr-2 h-4 w-4" />
                                    View on {post.platform.charAt(0).toUpperCase() + post.platform.slice(1)}
                                  </a>
                                </DropdownMenuItem>
                              )}
                              <DropdownMenuItem>View Analytics</DropdownMenuItem>
                              <DropdownMenuItem>Copy Link</DropdownMenuItem>
                            </>
                          ) : post.status === "scheduled" ? (
                            <>
                              <DropdownMenuItem>Edit Post</DropdownMenuItem>
                              <DropdownMenuItem>Reschedule</DropdownMenuItem>
                              <DropdownMenuItem>Publish Now</DropdownMenuItem>
                            </>
                          ) : (
                            <>
                              <DropdownMenuItem>Edit Draft</DropdownMenuItem>
                              <DropdownMenuItem>Schedule</DropdownMenuItem>
                              <DropdownMenuItem>Publish Now</DropdownMenuItem>
                            </>
                          )}
                          <DropdownMenuSeparator />
                          <DropdownMenuItem className="text-destructive">
                            <Trash2 className="mr-2 h-4 w-4" />
                            <span>Delete Post</span>
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </CardHeader>
                      <CardContent>
                        <p className="text-sm whitespace-pre-wrap">{post.content}</p>
                        {post.hashtags && post.hashtags.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-2">
                            {(post.hashtags || []).map((hashtag, index) => (
                              <Badge key={index} variant="secondary" className="text-xs">
                                #{hashtag}
                              </Badge>
                            ))}
                          </div>
                        )}
                      </CardContent>
                      {post.status === "published" && (
                        <CardFooter className="border-t pt-4">
                          <div className="flex w-full justify-between text-sm text-muted-foreground">
                            <div className="flex items-center gap-1">
                              <Heart className="h-4 w-4" />
                              <span>{post.metrics?.likes?.toLocaleString() || 0}</span>
                            </div>
                            <div className="flex items-center gap-1">
                              <Repeat className="h-4 w-4" />
                              <span>{post.metrics?.shares?.toLocaleString() || 0}</span>
                            </div>
                            <div className="flex items-center gap-1">
                              <MessageCircle className="h-4 w-4" />
                              <span>{post.metrics?.comments?.toLocaleString() || 0}</span>
                            </div>
                            <div className="flex items-center gap-1">
                              <span>{post.metrics?.views?.toLocaleString() || 0} views</span>
                            </div>
                            <div className="flex items-center gap-1">
                              <span>{post.metrics?.engagement_rate?.toFixed(1) || '0.0'}% engagement</span>
                            </div>
                          </div>
                        </CardFooter>
                      )}
                      {(post.status === "scheduled" || post.status === "draft") && (
                        <CardFooter className="border-t pt-4">
                          <div className="flex w-full justify-end gap-2">
                            <Button variant="outline" size="sm">
                              <Edit className="mr-2 h-4 w-4" />
                              Edit
                            </Button>
                            {post.status === "draft" ? (
                              <Button size="sm">Publish</Button>
                            ) : (
                              <Button size="sm">Reschedule</Button>
                            )}
                          </div>
                        </CardFooter>
                      )}
                    </Card>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
