"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import { Calendar, Download, LineChart, PieChart, Share2, Twitter, Activity, TrendingUp, MessageSquare } from "lucide-react"
import { Area, AreaChart, Cell, Pie, PieChart as RechartsePieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { toast } from "@/hooks/use-toast"

const COLORS = [
  "hsl(var(--chart-1))",
  "hsl(var(--chart-2))",
  "hsl(var(--chart-3))",
  "hsl(var(--chart-4))",
  "hsl(var(--chart-5))",
]

export default function SocialAnalyticsPage() {
  const [timeRange, setTimeRange] = useState("30d")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [selectedPlatform, setSelectedPlatform] = useState<string>("all")
  const [isLoading, setIsLoading] = useState(true)
  const [overviewStats, setOverviewStats] = useState<any>(null)
  const [characters, setCharacters] = useState<any[]>([])
  const [postingTimes, setPostingTimes] = useState<any>(null)

  const fetchAnalyticsData = async () => {
    try {
      setIsLoading(true)
      
      // First fetch overview stats and posting times
      const [overviewResponse, postingTimesResponse] = await Promise.all([
        api.getSocialStatsOverview(),
        api.getPostingTimesStats()
      ])
      
      console.log('Overview Response:', overviewResponse)
      console.log('Overview Response Data:', overviewResponse.data)
      console.log('Posting Times Response:', postingTimesResponse)
      console.log('Posting Times Response Data:', postingTimesResponse.data)
      
      if (overviewResponse.success) {
        console.log('Setting overview stats:', overviewResponse.data)
        setOverviewStats(overviewResponse.data)
      }
      
      if (postingTimesResponse.success) {
        console.log('Posting times data:', postingTimesResponse.data)
        setPostingTimes(postingTimesResponse.data)
      }
      
      // Get all characters and connected platforms data
      const [charactersResponse, connectedPlatformsResponse] = await Promise.all([
        api.getCharacters(),
        api.getConnectedPlatforms()
      ])
      
      console.log('Characters Response:', charactersResponse)
      console.log('Connected Platforms Response:', connectedPlatformsResponse)
      
      if (charactersResponse.success && charactersResponse.data) {
        console.log('All characters data:', charactersResponse.data)
        console.log('Connected platforms data:', connectedPlatformsResponse.data)
        
        const charactersWithStats = await Promise.all(
          charactersResponse.data.map(async (character: any) => {
            console.log('Processing Character:', character)
            
            // Get character stats
            const statsResponse = await api.getCharacterStats(character.id)
            console.log(`Character ${character.id} stats response:`, statsResponse)
            
            // Find connected platforms for this character from connected platforms response
            let connectedPlatforms: string[] = []
            if (connectedPlatformsResponse.success && connectedPlatformsResponse.data) {
              const connectedCharacter = connectedPlatformsResponse.data.find(
                (cp: any) => cp.character_id === character.id
              )
              if (connectedCharacter && connectedCharacter.connected_platforms) {
                connectedPlatforms = connectedCharacter.connected_platforms.map((p: any) => p.platform)
              }
            }
            
            return {
              id: character.id,
              name: character.name,
              avatar_url: character.avatar_url,
              stats: statsResponse.success ? statsResponse.data : null,
              connected_platforms: connectedPlatforms,
              description: character.description || character.personality
            }
          })
        )
        
        console.log('Final characters with stats:', charactersWithStats)
        setCharacters(charactersWithStats)
      }
      
    } catch (error) {
      console.error('Failed to fetch analytics data:', error)
      toast({
        title: "Error",
        description: "Failed to load analytics data",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchAnalyticsData()
  }, [timeRange])

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Social Media", href: "/social" },
          { title: "Analytics" }
        ]}
      >
        <Button variant="outline" size="sm" className="h-8 gap-1">
          <Download className="h-4 w-4" />
          <span>Export</span>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-col gap-2 sm:flex-row">
              <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                <SelectTrigger className="w-full sm:w-[150px]">
                  <SelectValue placeholder="All Characters" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Characters</SelectItem>
                  <SelectItem value="char-1">Alex Tech</SelectItem>
                  <SelectItem value="char-2">Maya Johnson</SelectItem>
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
              <Popover>
                <PopoverTrigger asChild>
                  <Button variant="outline" size="sm" className="h-9 gap-1">
                    <Calendar className="h-4 w-4" />
                    <span>
                      {timeRange === "7d"
                        ? "Last 7 days"
                        : timeRange === "30d"
                          ? "Last 30 days"
                          : timeRange === "90d"
                            ? "Last 90 days"
                            : "Custom"}
                    </span>
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0" align="end">
                  <div className="p-2">
                    <div className="space-y-1">
                      <Button
                        variant={timeRange === "7d" ? "default" : "ghost"}
                        size="sm"
                        className="w-full justify-start"
                        onClick={() => setTimeRange("7d")}
                      >
                        Last 7 days
                      </Button>
                      <Button
                        variant={timeRange === "30d" ? "default" : "ghost"}
                        size="sm"
                        className="w-full justify-start"
                        onClick={() => setTimeRange("30d")}
                      >
                        Last 30 days
                      </Button>
                      <Button
                        variant={timeRange === "90d" ? "default" : "ghost"}
                        size="sm"
                        className="w-full justify-start"
                        onClick={() => setTimeRange("90d")}
                      >
                        Last 90 days
                      </Button>
                    </div>
                    <Separator className="my-2" />
                    <div className="space-y-2">
                      <h4 className="text-sm font-medium">Custom Range</h4>
                      <div className="flex gap-2">
                        <Button variant="outline" size="sm" className="w-full">
                          Apply
                        </Button>
                      </div>
                    </div>
                  </div>
                </PopoverContent>
              </Popover>
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {isLoading ? (
              Array.from({ length: 4 }).map((_, i) => (
                <Card key={i}>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <Skeleton className="h-4 w-24" />
                    <Skeleton className="h-4 w-4" />
                  </CardHeader>
                  <CardContent>
                    <Skeleton className="h-8 w-16 mb-2" />
                    <Skeleton className="h-3 w-32" />
                  </CardContent>
                </Card>
              ))
            ) : (
              <>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Engagement Rate</CardTitle>
                    <TrendingUp className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{overviewStats?.engagement_rate || 0}%</div>
                    <p className="text-xs text-muted-foreground">
                      Average engagement across all platforms
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Activity Score</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{overviewStats?.activity_score || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Overall activity performance
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Engagements</CardTitle>
                    <MessageSquare className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{overviewStats?.total_engagements?.toLocaleString() || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Likes, comments, shares combined
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Posts</CardTitle>
                    <Share2 className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{overviewStats?.total_posts || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Posts across all platforms
                    </p>
                  </CardContent>
                </Card>
              </>
            )}
          </div>

          <div className="grid gap-6 md:grid-cols-7">
            <Card className="md:col-span-4">
              <CardHeader>
                <CardTitle>Follower Growth</CardTitle>
                <CardDescription>Follower count over time</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-[300px] w-full">
                  {isLoading ? (
                    <div className="flex h-full items-center justify-center">
                      <Skeleton className="h-full w-full" />
                    </div>
                  ) : (() => {
                      console.log('Checking follower_growth data:', overviewStats?.follower_growth)
                      console.log('Is array?', Array.isArray(overviewStats?.follower_growth))
                      console.log('Length:', overviewStats?.follower_growth?.length)
                      return overviewStats?.follower_growth && Array.isArray(overviewStats.follower_growth) && overviewStats.follower_growth.length > 0
                    })() ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={overviewStats.follower_growth}>
                        <defs>
                          <linearGradient id="colorFollowers" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                            <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <XAxis
                          dataKey="date"
                          stroke="hsl(var(--muted-foreground))"
                          fontSize={12}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                        />
                        <YAxis
                          stroke="hsl(var(--muted-foreground))"
                          fontSize={12}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={(value) => `${value}`}
                        />
                        <Tooltip
                          content={({ active, payload, label }) => {
                            if (active && payload && payload.length) {
                              return (
                                <div className="rounded-lg border bg-background p-2 shadow-sm">
                                  <div className="grid grid-cols-2 gap-2">
                                    <div className="flex flex-col">
                                      <span className="text-[0.70rem] uppercase text-muted-foreground">
                                        Date
                                      </span>
                                      <span className="font-bold text-muted-foreground">
                                        {new Date(label).toLocaleDateString()}
                                      </span>
                                    </div>
                                    <div className="flex flex-col">
                                      <span className="text-[0.70rem] uppercase text-muted-foreground">
                                        Followers
                                      </span>
                                      <span className="font-bold">
                                        {payload[0]?.value?.toLocaleString()}
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              )
                            }
                            return null
                          }}
                        />
                        <Area
                          type="monotone"
                          dataKey="followers"
                          stroke="hsl(var(--primary))"
                          fillOpacity={1}
                          fill="url(#colorFollowers)"
                          strokeWidth={2}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="flex h-full items-center justify-center rounded-md border border-dashed">
                      <div className="flex flex-col items-center gap-2 text-center">
                        <LineChart className="h-8 w-8 text-muted-foreground" />
                        <div className="text-sm font-medium">No data available</div>
                        <div className="text-xs text-muted-foreground">
                          Connect platforms to see follower growth
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
            <Card className="md:col-span-3">
              <CardHeader>
                <CardTitle>Engagement by Type</CardTitle>
                <CardDescription>Distribution of engagement actions</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-[300px] w-full">
                  {isLoading ? (
                    <div className="flex h-full items-center justify-center">
                      <Skeleton className="h-full w-full" />
                    </div>
                  ) : (() => {
                      console.log('Checking engagement_by_type data:', overviewStats?.engagement_by_type)
                      console.log('Type:', typeof overviewStats?.engagement_by_type)
                      console.log('Keys:', Object.keys(overviewStats?.engagement_by_type || {}))
                      return overviewStats?.engagement_by_type && typeof overviewStats.engagement_by_type === 'object' && Object.keys(overviewStats.engagement_by_type).length > 0
                    })() ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <RechartsePieChart>
                        <Pie
                          data={Object.entries(overviewStats.engagement_by_type).map(([key, value]) => ({
                            name: key.charAt(0).toUpperCase() + key.slice(1),
                            value: value,
                          }))}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                          outerRadius={80}
                          fill="#8884d8"
                          dataKey="value"
                        >
                          {Object.entries(overviewStats.engagement_by_type).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </RechartsePieChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="flex h-full items-center justify-center rounded-md border border-dashed">
                      <div className="flex flex-col items-center gap-2 text-center">
                        <PieChart className="h-8 w-8 text-muted-foreground" />
                        <div className="text-sm font-medium">No data available</div>
                        <div className="text-xs text-muted-foreground">
                          Connect platforms to see engagement breakdown
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>

          <Tabs defaultValue="characters">
            <TabsList>
              <TabsTrigger value="characters">Characters</TabsTrigger>
              <TabsTrigger value="posting-times">Posting Times</TabsTrigger>
            </TabsList>
            <TabsContent value="characters" className="mt-6">
              <div className="grid gap-6 md:grid-cols-2">
                {isLoading ? (
                  Array.from({ length: 2 }).map((_, i) => (
                    <Card key={i}>
                      <CardHeader className="pb-2">
                        <div className="flex items-center gap-3">
                          <Skeleton className="h-10 w-10 rounded-full" />
                          <div className="space-y-2">
                            <Skeleton className="h-4 w-24" />
                            <Skeleton className="h-3 w-16" />
                          </div>
                        </div>
                      </CardHeader>
                      <CardContent>
                        <div className="grid grid-cols-2 gap-4">
                          {Array.from({ length: 4 }).map((_, j) => (
                            <div key={j} className="space-y-1">
                              <Skeleton className="h-3 w-16" />
                              <Skeleton className="h-6 w-12" />
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  ))
                ) : (
                  characters.map((character) => {
                    return (
                      <Card key={character.id}>
                        <CardHeader className="pb-2">
                          <div className="flex items-center gap-3">
                            <Avatar className="h-10 w-10">
                              <AvatarImage 
                                src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${encodeURIComponent(character.name)}`} 
                                alt={character.name} 
                              />
                              <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                            </Avatar>
                            <div>
                              <CardTitle className="text-base">{character.name}</CardTitle>
                              <div className="flex gap-1">
                                {character.connected_platforms?.map((platform: string) => (
                                  <Badge key={platform} variant="outline" className="flex items-center gap-1">
                                    {platform === "twitter" && <Twitter className="h-3 w-3" />}
                                    {platform === "instagram" && (
                                      <svg
                                        xmlns="http://www.w3.org/2000/svg"
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        strokeWidth="2"
                                        className="h-3 w-3"
                                      >
                                        <rect width="20" height="20" x="2" y="2" rx="5" ry="5" />
                                        <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
                                        <line x1="17.5" x2="17.51" y1="6.5" y2="6.5" />
                                      </svg>
                                    )}
                                    <span>{platform.charAt(0).toUpperCase() + platform.slice(1)}</span>
                                  </Badge>
                                )) || (
                                  <Badge variant="secondary">No platforms connected</Badge>
                                )}
                              </div>
                            </div>
                          </div>
                        </CardHeader>
                        <CardContent>
                          <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-1">
                              <div className="text-sm text-muted-foreground">Followers</div>
                              <div className="text-xl font-bold">{character.stats?.followers?.toLocaleString() || 0}</div>
                            </div>
                            <div className="space-y-1">
                              <div className="text-sm text-muted-foreground">Engagement Rate</div>
                              <div className="text-xl font-bold">{character.stats?.engagement_rate || 0}%</div>
                            </div>
                            <div className="space-y-1">
                              <div className="text-sm text-muted-foreground">Total Engagement</div>
                              <div className="text-xl font-bold">{character.stats?.total_engagements?.toLocaleString() || 0}</div>
                            </div>
                            <div className="space-y-1">
                              <div className="text-sm text-muted-foreground">Posts</div>
                              <div className="text-xl font-bold">{character.stats?.total_posts || 0}</div>
                            </div>
                          </div>
                        </CardContent>
                        <CardFooter>
                          <Button asChild variant="outline" className="w-full">
                            <Link href={`/characters/${character.id}`}>View Character</Link>
                          </Button>
                        </CardFooter>
                      </Card>
                    )
                  })
                )}
              </div>
            </TabsContent>
            <TabsContent value="posting-times" className="mt-6">
              <Card>
                <CardHeader>
                  <CardTitle>Optimal Posting Times</CardTitle>
                  <CardDescription>Analysis of engagement by time of day</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="h-[300px] w-full">
                    {isLoading ? (
                      <div className="flex h-full items-center justify-center">
                        <Skeleton className="h-full w-full" />
                      </div>
                    ) : postingTimes && Object.keys(postingTimes).length > 0 ? (
                      <div className="flex h-full items-center justify-center rounded-md border border-dashed">
                        <div className="flex flex-col items-center gap-2 text-center">
                          <LineChart className="h-8 w-8 text-muted-foreground" />
                          <div className="text-sm font-medium">Posting Time Analysis</div>
                          <div className="text-xs text-muted-foreground">
                            {Object.keys(postingTimes).length} time periods analyzed
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className="flex h-full items-center justify-center rounded-md border border-dashed">
                        <div className="flex flex-col items-center gap-2 text-center">
                          <LineChart className="h-8 w-8 text-muted-foreground" />
                          <div className="text-sm font-medium">No posting data available</div>
                          <div className="text-xs text-muted-foreground">
                            Start posting content to see optimal times
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                  {postingTimes && Object.keys(postingTimes).length > 0 && (
                    <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3">
                      {Object.entries(postingTimes).map(([timeRange, data]: [string, any]) => {
                        const engagementValue = typeof data === 'object' ? (data.engagement_rate || data.value || 0) : (data || 0)
                        const displayValue = typeof engagementValue === 'number' ? engagementValue : 0
                        const barWidth = Math.min(Math.max(displayValue * 10, 5), 100)
                        
                        return (
                          <div key={timeRange} className="space-y-1">
                            <div className="text-sm font-medium">{timeRange}</div>
                            <div className="h-2 rounded-full bg-secondary">
                              <div 
                                className="h-full rounded-full bg-primary" 
                                style={{ width: `${barWidth}%` }} 
                              />
                            </div>
                            <div className="text-xs text-muted-foreground">
                              {displayValue.toFixed(1)}% engagement
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  )}
                </CardContent>
                <CardFooter>
                  <Button variant="outline" className="w-full">
                    Schedule Posts at Optimal Times
                  </Button>
                </CardFooter>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}
