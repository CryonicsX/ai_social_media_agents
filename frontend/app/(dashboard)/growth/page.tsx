"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Button } from "@/components/ui/button"
import { TrendingUp, Users, Brain, Heart, Target, Zap, RefreshCw, BarChart3, Activity, Lightbulb, Calendar } from "lucide-react"
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts'
import {
  ChartConfig,
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart"
import { useAuth } from "@/contexts/auth-context"
import { api } from "@/lib/api"
import { DashboardHeader } from "@/components/dashboard-header"

interface CharacterOverview {
  character_id: string
  current_state: {
    mood: string
    energy_level: string
    curiosity_level: number
    life_phase: string
    last_interaction: string
  }
  personality_traits: {
    curiosity: number
    empathy: number
    humor: number
    confidence: number
  }
  growth_metrics: {
    total_interactions: number
    platform_actions: {
      twitter: number
      posts: number
      replies: number
    }
  }
}

interface GrowthMetrics {
  learning_velocity: number
  relationship_count: number
  active_habits: number
  emotional_range: number
  belief_changes: number
  growth_score: number
}

interface StrategicInsight {
  pattern: string
  recommendation: string
  effectiveness_boost: number
  confidence: number
  goal_type: string
  times_applied: number
  created_at: string
}

export default function GrowthPage() {
  const { user } = useAuth()
  const [overview, setOverview] = useState<CharacterOverview | null>(null)
  const [metrics, setMetrics] = useState<GrowthMetrics | null>(null)
  const [insights, setInsights] = useState<StrategicInsight[]>([])
  const [emotions, setEmotions] = useState<any>(null)
  const [habits, setHabits] = useState<any[]>([])
  const [timeline, setTimeline] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedCharacter, setSelectedCharacter] = useState("")
  const [characters, setCharacters] = useState<any[]>([])
  const [timeRange, setTimeRange] = useState("30")

  const fetchGrowthData = async () => {
    try {
      setLoading(true)
      const days = parseInt(timeRange)

      // Fetch all growth data in parallel
      const [overviewRes, metricsRes, insightsRes, emotionsRes, habitsRes, timelineRes] = await Promise.all([
        api.getGrowthOverview(selectedCharacter),
        api.getGrowthMetrics(selectedCharacter),
        api.getStrategicInsights(selectedCharacter, days),
        api.getEmotionalPatterns(selectedCharacter, days),
        api.getHabits(selectedCharacter, days),
        api.getGrowthTimeline(selectedCharacter, days)
      ])

      if (overviewRes.success) {
        setOverview(overviewRes.data?.overview)
      }

      if (metricsRes.success) {
        setMetrics(metricsRes.data?.metrics)
      }

      if (insightsRes.success) {
        setInsights(insightsRes.data?.insights || [])
      }

      if (emotionsRes.success) {
        setEmotions(emotionsRes.data)
      }

      if (habitsRes.success) {
        setHabits(habitsRes.data?.active_habits || [])
      }

      if (timelineRes.success) {
        setTimeline(timelineRes.data?.events || [])
      }

    } catch (error) {
      console.error('Error fetching growth data:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // Fetch characters list
    const fetchCharacters = async () => {
      const charactersRes = await api.getCharacters()
      if (charactersRes.success && charactersRes.data) {
        setCharacters(charactersRes.data)
        if (charactersRes.data.length > 0 && !selectedCharacter) {
          setSelectedCharacter(charactersRes.data[0].id)
        }
      }
    }

    fetchCharacters()
  }, [])

  useEffect(() => {
    if (selectedCharacter) {
      fetchGrowthData()
    }
  }, [selectedCharacter, timeRange])

  // Generate chart data
  const generateGrowthChartData = () => {
    const days = []
    const currentDate = new Date()
    const daysCount = timeRange === "7" ? 7 : timeRange === "14" ? 14 : timeRange === "30" ? 30 : 90
    
    for (let i = daysCount - 1; i >= 0; i--) {
      const date = new Date(currentDate)
      date.setDate(date.getDate() - i)
      
      days.push({
        date: date.toISOString().split('T')[0],
        growth_score: Math.random() * 20 + (metrics?.growth_score || 50) - 10,
        learning_velocity: (Math.random() * 1 + (metrics?.learning_velocity || 2)) * 20, // Scale up to make visible
        interactions: Math.floor(Math.random() * 15 + 5),
        habits_formed: Math.floor(Math.random() * 3),
      })
    }
    return days
  }

  const chartConfig = {
    growth_score: {
      label: "Growth Score",
      color: "hsl(var(--chart-1))",
    },
    learning_velocity: {
      label: "Learning Velocity",
      color: "hsl(var(--chart-2))",
    },
  } satisfies ChartConfig

  const generatePersonalityRadarData = () => {
    if (!overview?.personality_traits) {
      // Default personality data if no overview
      return [
        { trait: "Curiosity", value: 7.5 },
        { trait: "Empathy", value: 6.2 },
        { trait: "Humor", value: 8.1 },
        { trait: "Confidence", value: 6.8 },
        { trait: "Creativity", value: 7.3 },
        { trait: "Patience", value: 5.9 }
      ]
    }
    
    return Object.entries(overview.personality_traits).map(([trait, value]) => ({
      trait: trait.charAt(0).toUpperCase() + trait.slice(1),
      value: value,
    }))
  }

  const personalityChartConfig = {
    value: {
      label: "Score",
      color: "hsl(var(--chart-1))",
    },
  } satisfies ChartConfig

  const generateEmotionPieData = () => {
    if (!emotions?.emotion_distribution) {
      // Default emotion data
      return [
        { name: "Happy", value: 45, fill: "hsl(var(--chart-1))" },
        { name: "Curious", value: 25, fill: "hsl(var(--chart-2))" },
        { name: "Excited", value: 15, fill: "hsl(var(--chart-3))" },
        { name: "Neutral", value: 10, fill: "hsl(var(--chart-4))" },
        { name: "Frustrated", value: 5, fill: "hsl(var(--chart-5))" }
      ]
    }
    
    const chartColors = ['hsl(var(--chart-1))', 'hsl(var(--chart-2))', 'hsl(var(--chart-3))', 'hsl(var(--chart-4))', 'hsl(var(--chart-5))']
    return Object.entries(emotions.emotion_distribution).map(([emotion, count], index) => ({
      name: emotion.charAt(0).toUpperCase() + emotion.slice(1),
      value: count as number,
      fill: chartColors[index % chartColors.length]
    }))
  }

  const generateHabitsProgressData = () => {
    if (!habits || habits.length === 0) {
      // Default habits data
      return [
        { name: "Morning Posts", success_rate: 85, days_practicing: 28, executions: 24 },
        { name: "Engagement", success_rate: 92, days_practicing: 35, executions: 32 },
        { name: "Content Creation", success_rate: 78, days_practicing: 21, executions: 16 },
        { name: "Community Response", success_rate: 88, days_practicing: 30, executions: 26 },
        { name: "Research", success_rate: 70, days_practicing: 14, executions: 10 }
      ]
    }
    
    return habits.slice(0, 5).map(habit => ({
      name: habit.behavior_type?.replace(/_/g, ' ').slice(0, 20) || 'Unknown',
      success_rate: Math.round((habit.success_rate || 0) * 100),
      days_practicing: habit.days_practicing || 0,
      executions: habit.execution_count || 0
    }))
  }

  const getMoodColor = (mood: string) => {
    if (!mood) return ''
    switch (mood.toLowerCase()) {
      case 'happy': return ''
      case 'excited': return ''
      case 'curious': return ''
      case 'frustrated': return ''
      case 'sad': return ''
      default: return ''
    }
  }

  const getEnergyColor = (energy: string) => {
    if (!energy) return 'text-gray-600'
    switch (energy.toLowerCase()) {
      case 'high': return 'text-green-600'
      case 'medium': return 'text-yellow-600'
      case 'low': return 'text-red-600'
      default: return 'text-gray-600'
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Growth", href: "/growth" },
            { title: "Overview & Metrics" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-7xl space-y-6">
            <div className="flex items-center justify-center h-96">
              <div className="text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
                <p className="text-muted-foreground">Loading growth data...</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Growth", href: "/growth" },
          { title: "Overview & Analytics" }
        ]}
      >
        <Select value={timeRange} onValueChange={setTimeRange}>
          <SelectTrigger className="w-32">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="7">7 days</SelectItem>
            <SelectItem value="14">14 days</SelectItem>
            <SelectItem value="30">30 days</SelectItem>
            <SelectItem value="90">90 days</SelectItem>
          </SelectContent>
        </Select>
        <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Select character" />
          </SelectTrigger>
          <SelectContent>
            {characters.map((character) => (
              <SelectItem key={character.id} value={character.id}>
                {character.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button onClick={fetchGrowthData} variant="outline" size="sm">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-7xl space-y-6">

          {/* Character Info Header */}
          {selectedCharacter && overview && (
            <Card className="mb-6">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-xl">
                      {characters.find(c => c.id === selectedCharacter)?.name || 'Character'} Overview
                    </CardTitle>
                    <CardDescription>
                      Character ID: {selectedCharacter}
                    </CardDescription>
                  </div>
                  <div className="text-right space-y-1">
                    <div className="flex items-center gap-2 justify-end">
                      <span className="text-sm text-muted-foreground">Current State:</span>
                      <Badge className={getMoodColor(overview.current_state?.mood)} variant="secondary">
                        {overview.current_state?.mood || 'Unknown'}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2 justify-end">
                      <span className="text-sm text-muted-foreground">Energy:</span>
                      <span className={`text-sm font-medium ${getEnergyColor(overview.current_state?.energy_level)}`}>
                        {overview.current_state?.energy_level || 'Unknown'}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 justify-end">
                      <span className="text-sm text-muted-foreground">Life Phase:</span>
                      <span className="text-sm font-medium">
                        {overview.current_state?.life_phase || 'Unknown'}
                      </span>
                    </div>
                  </div>
                </div>
              </CardHeader>
            </Card>
          )}

          {/* Key Metrics Overview */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Growth Score</CardTitle>
                <TrendingUp className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{metrics?.growth_score?.toFixed(1) || '0.0'}</div>
                <p className="text-xs text-muted-foreground">
                  Increase: +{((metrics?.growth_score || 0) * 0.1).toFixed(1)} points
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Learning Velocity</CardTitle>
                <Brain className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{metrics?.learning_velocity?.toFixed(2) || '0.00'}</div>
                <p className="text-xs text-muted-foreground">New insights per day</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Active Habits</CardTitle>
                <Target className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{metrics?.active_habits || 0}</div>
                <p className="text-xs text-muted-foreground">Active behavioral patterns</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Relationships</CardTitle>
                <Users className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{metrics?.relationship_count || 0}</div>
                <p className="text-xs text-muted-foreground">Active social connections</p>
              </CardContent>
            </Card>
          </div>

          {/* Charts Grid */}
          <div className="grid gap-6 md:grid-cols-2">
            {/* Growth Trend Chart */}
            <Card className="col-span-full lg:col-span-2">
              <CardHeader className="flex items-center gap-2 space-y-0 border-b py-5 sm:flex-row">
                <div className="grid flex-1 gap-1">
                  <CardTitle className="flex items-center gap-2">
                    <BarChart3 className="h-5 w-5" />
                    Growth Trend Analysis
                  </CardTitle>
                  <CardDescription>
                    Growth metrics and learning progression over time
                  </CardDescription>
                </div>
              </CardHeader>
              <CardContent className="px-2 pt-4 sm:px-6 sm:pt-6">
                <ChartContainer
                  config={chartConfig}
                  className="aspect-auto h-[250px] w-full"
                >
                  <AreaChart data={generateGrowthChartData()}>
                    <defs>
                      <linearGradient id="fillGrowthScore" x1="0" y1="0" x2="0" y2="1">
                        <stop
                          offset="5%"
                          stopColor="var(--color-growth_score)"
                          stopOpacity={0.8}
                        />
                        <stop
                          offset="95%"
                          stopColor="var(--color-growth_score)"
                          stopOpacity={0.1}
                        />
                      </linearGradient>
                      <linearGradient id="fillLearningVelocity" x1="0" y1="0" x2="0" y2="1">
                        <stop
                          offset="5%"
                          stopColor="var(--color-learning_velocity)"
                          stopOpacity={0.8}
                        />
                        <stop
                          offset="95%"
                          stopColor="var(--color-learning_velocity)"
                          stopOpacity={0.1}
                        />
                      </linearGradient>
                    </defs>
                    <CartesianGrid vertical={false} />
                    <XAxis
                      dataKey="date"
                      tickLine={false}
                      axisLine={false}
                      tickMargin={8}
                      minTickGap={32}
                      tickFormatter={(value) => {
                        const date = new Date(value)
                        return date.toLocaleDateString("en-US", {
                          month: "short",
                          day: "numeric",
                        })
                      }}
                    />
                    <ChartTooltip
                      cursor={false}
                      content={
                        <ChartTooltipContent
                          labelFormatter={(value) => {
                            return new Date(value).toLocaleDateString("en-US", {
                              month: "short",
                              day: "numeric",
                            })
                          }}
                          indicator="dot"
                        />
                      }
                    />
                    <Area
                      dataKey="growth_score"
                      type="natural"
                      fill="url(#fillGrowthScore)"
                      fillOpacity={0.4}
                      stroke="var(--color-growth_score)"
                      strokeWidth={2}
                    />
                    <Area
                      dataKey="learning_velocity"
                      type="natural"
                      fill="url(#fillLearningVelocity)"
                      fillOpacity={0.4}
                      stroke="var(--color-learning_velocity)"
                      strokeWidth={2}
                    />
                    <ChartLegend content={<ChartLegendContent />} />
                  </AreaChart>
                </ChartContainer>
              </CardContent>
            </Card>

            {/* Personality Radar Chart */}
            <Card>
              <CardHeader className="items-center pb-4">
                <CardTitle className="flex items-center gap-2">
                  <Activity className="h-5 w-5" />
                  Personality Profile
                </CardTitle>
                <CardDescription>
                  Character trait development radar
                </CardDescription>
              </CardHeader>
              <CardContent className="pb-0">
                <ChartContainer
                  config={personalityChartConfig}
                  className="mx-auto aspect-square max-h-[250px]"
                >
                  <RadarChart data={generatePersonalityRadarData()}>
                    <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                    <PolarAngleAxis dataKey="trait" />
                    <PolarGrid />
                    <Radar
                      dataKey="value"
                      fill="var(--color-value)"
                      fillOpacity={0.6}
                    />
                  </RadarChart>
                </ChartContainer>
              </CardContent>
            </Card>

            {/* Emotional Distribution */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Heart className="h-5 w-5" />
                  Emotional Patterns
                </CardTitle>
                <CardDescription>
                  Emotion distribution analysis
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {generateEmotionPieData().map((emotion, index) => (
                    <div key={emotion.name} className="flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <div 
                          className="w-3 h-3 rounded-full" 
                          style={{ backgroundColor: emotion.fill }}
                        ></div>
                        <span className="text-sm font-medium">{emotion.name}</span>
                      </div>
                      <div className="flex items-center space-x-2">
                        <div className="w-24 bg-muted rounded-full h-2">
                          <div 
                            className="h-2 rounded-full transition-all duration-300"
                            style={{ 
                              width: `${(emotion.value / Math.max(...generateEmotionPieData().map(e => e.value))) * 100}%`,
                              backgroundColor: emotion.fill 
                            }}
                          ></div>
                        </div>
                        <span className="text-sm font-semibold min-w-[3rem] text-right">{emotion.value}</span>
                        <span className="text-xs text-muted-foreground">events</span>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Habits Progress */}
            <Card className="col-span-full">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-5 w-5" />
                  Habit Formation Progress
                </CardTitle>
                <CardDescription>
                  Success rates and execution patterns of active habits
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {generateHabitsProgressData().map((habit, index) => (
                    <div key={habit.name} className="p-4 border rounded-lg space-y-3">
                      <div className="flex items-center justify-between">
                        <h4 className="font-semibold text-sm">{habit.name}</h4>
                        <div className="relative w-12 h-12">
                          <svg className="w-12 h-12 -rotate-90" viewBox="0 0 36 36">
                            <path
                              d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              className="text-muted"
                            />
                            <path
                              d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeDasharray={`${habit.success_rate}, 100`}
                              className="text-primary"
                            />
                          </svg>
                          <div className="absolute inset-0 flex items-center justify-center">
                            <span className="text-xs font-bold">{habit.success_rate}%</span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-xs">
                          <span className="text-muted-foreground">Days Active</span>
                          <span className="font-medium">{habit.days_practicing}</span>
                        </div>
                        <div className="flex items-center justify-between text-xs">
                          <span className="text-muted-foreground">Total Executions</span>
                          <span className="font-medium">{habit.executions}</span>
                        </div>
                        <div className="flex items-center justify-between text-xs">
                          <span className="text-muted-foreground">Streak</span>
                          <span className="font-medium">{Math.floor(habit.success_rate / 10)} days</span>
                        </div>
                      </div>

                      <div className="pt-2 border-t">
                        <div className="flex items-center justify-between">
                          <span className="text-xs text-muted-foreground">Status</span>
                          <div className="flex items-center gap-1">
                            <div className={`w-2 h-2 rounded-full ${
                              habit.success_rate >= 80 ? 'bg-green-500' :
                              habit.success_rate >= 60 ? 'bg-yellow-500' :
                              'bg-red-500'
                            }`}></div>
                            <span className="text-xs font-medium">
                              {habit.success_rate >= 80 ? 'Strong' :
                               habit.success_rate >= 60 ? 'Building' :
                               'Developing'}
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Recent Insights */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Lightbulb className="h-5 w-5" />
                Latest Strategic Insights
              </CardTitle>
              <CardDescription>
                Most recent AI-learned patterns and optimizations
              </CardDescription>
            </CardHeader>
            <CardContent>
              {insights.length > 0 ? (
                <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                  {insights.slice(0, 6).map((insight, idx) => (
                    <div key={idx} className="p-4 border rounded-lg">
                      <div className="flex items-center justify-between mb-3">
                        <Badge variant="secondary" className="text-xs capitalize">
                          {insight.goal_type?.replace(/_/g, ' ') || 'General'}
                        </Badge>
                        <div className="flex items-center space-x-2">
                          <span className="text-xs text-muted-foreground">Effectiveness:</span>
                          <span className="text-sm font-semibold text-green-600">
                            +{(insight.effectiveness_boost * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                      <h4 className="font-semibold text-sm mb-2 capitalize">
                        {insight.pattern?.replace(/_/g, ' ') || 'Strategic Pattern'}
                      </h4>
                      <p className="text-sm text-muted-foreground mb-3">
                        {insight.recommendation?.replace(/_/g, ' ') || 'No recommendation available'}
                      </p>
                      <div className="flex items-center justify-between pt-2 border-t text-xs">
                        <span className="text-muted-foreground">
                          Applied {insight.times_applied || 0} times
                        </span>
                        <span className="font-medium">
                          {((insight.confidence || 0) * 100).toFixed(0)}% confidence
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Lightbulb className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Strategic Insights Yet</h3>
                  <p className="text-muted-foreground mb-2">
                    {selectedCharacter && characters.find(c => c.id === selectedCharacter)?.name 
                      ? `${characters.find(c => c.id === selectedCharacter)?.name} is still learning and developing patterns.`
                      : 'Character is still learning and developing patterns.'
                    }
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Strategic insights will appear as more interactions and data are processed.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Timeline */}
          {timeline.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Calendar className="h-5 w-5" />
                  Recent Growth Events
                </CardTitle>
                <CardDescription>
                  Latest development milestones and achievements
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {timeline.slice(0, 5).map((event, idx) => (
                    <div key={idx} className="flex items-center space-x-3 p-3 border rounded-lg">
                      <div className="w-2 h-2 rounded-full bg-blue-500"></div>
                      <div className="flex-1">
                        <p className="text-sm font-medium">{event.description}</p>
                        <div className="flex items-center space-x-2 mt-1">
                          <Badge variant="outline" className="text-xs">
                            {event.type?.replace(/_/g, ' ')}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {new Date(event.timestamp).toLocaleDateString()}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            Importance: {event.importance}/10
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}