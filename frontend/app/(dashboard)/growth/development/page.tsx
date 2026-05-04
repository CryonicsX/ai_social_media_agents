"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Heart, Users, Brain, Target, Clock, Calendar, TrendingUp, RefreshCw } from "lucide-react"
import { useAuth } from "@/contexts/auth-context"
import { api } from "@/lib/api"
import { DashboardHeader } from "@/components/dashboard-header"

export default function DevelopmentPage() {
  const { user } = useAuth()
  const [loading, setLoading] = useState(true)
  const [selectedCharacter, setSelectedCharacter] = useState("")
  const [characters, setCharacters] = useState<any[]>([])
  const [timeRange, setTimeRange] = useState("30")

  // Data states
  const [insights, setInsights] = useState<any[]>([])
  const [emotions, setEmotions] = useState<any>(null)
  const [relationships, setRelationships] = useState<any[]>([])
  const [habits, setHabits] = useState<any[]>([])
  const [timeline, setTimeline] = useState<any[]>([])

  const fetchDevelopmentData = async () => {
    try {
      setLoading(true)
      const days = parseInt(timeRange)

      // Fetch all development data
      const [insightsRes, emotionsRes, relationshipsRes, habitsRes, timelineRes] = await Promise.all([
        api.getStrategicInsights(selectedCharacter, days),
        api.getEmotionalPatterns(selectedCharacter, days),
        api.getRelationships(selectedCharacter),
        api.getHabits(selectedCharacter, days),
        api.getGrowthTimeline(selectedCharacter, days)
      ])

      if (insightsRes.success) {
        setInsights(insightsRes.data?.insights || [])
      }

      if (emotionsRes.success) {
        setEmotions(emotionsRes.data)
      }

      if (relationshipsRes.success) {
        setRelationships(relationshipsRes.data?.relationships || [])
      }

      if (habitsRes.success) {
        setHabits(habitsRes.data?.active_habits || [])
      }

      if (timelineRes.success) {
        setTimeline(timelineRes.data?.events || [])
      }

    } catch (error) {
      console.error('Error fetching development data:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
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
      fetchDevelopmentData()
    }
  }, [selectedCharacter, timeRange])

  const getEmotionColor = (emotion: string) => {
    if (!emotion) return 'bg-gray-200'
    switch (emotion.toLowerCase()) {
      case 'happy': return 'bg-green-200'
      case 'excited': return 'bg-yellow-200'
      case 'curious': return 'bg-blue-200'
      case 'frustrated': return 'bg-red-200'
      case 'sad': return 'bg-gray-300'
      case 'angry': return 'bg-red-300'
      case 'neutral': return 'bg-gray-200'
      case 'disappointed': return 'bg-orange-200'
      default: return 'bg-gray-200'
    }
  }

  const getRelationshipStrength = (phase: string) => {
    if (!phase) return 1
    switch (phase.toLowerCase()) {
      case 'friend': return 3
      case 'acquaintance': return 1
      case 'close_friend': return 5
      default: return 1
    }
  }

  const getHabitIcon = (behaviorType: string) => {
    if (!behaviorType) return <Target className="h-4 w-4" />
    const type = behaviorType.toLowerCase()
    if (type.includes('tweet') || type.includes('post')) return <Target className="h-4 w-4" />
    if (type.includes('engagement')) return <Users className="h-4 w-4" />
    if (type.includes('morning')) return <Clock className="h-4 w-4" />
    if (type.includes('evening')) return <Clock className="h-4 w-4" />
    return <Target className="h-4 w-4" />
  }

  const getEventIcon = (type: string) => {
    if (!type) return <Calendar className="h-4 w-4" />
    switch (type.toLowerCase()) {
      case 'strategic_insight': return <Brain className="h-4 w-4" />
      case 'habit_formed': return <Target className="h-4 w-4" />
      case 'relationship_upgrade': return <Users className="h-4 w-4" />
      case 'belief_change': return <Heart className="h-4 w-4" />
      default: return <Calendar className="h-4 w-4" />
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Growth", href: "/growth" },
            { title: "Development" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-7xl space-y-6">
            <div className="flex items-center justify-center h-96">
              <div className="text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
                <p className="text-muted-foreground">Loading development data...</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const totalEmotions = emotions?.emotion_distribution 
    ? Object.values(emotions.emotion_distribution).reduce((sum: number, count: any) => sum + count, 0) 
    : 0

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Growth", href: "/growth" },
          { title: "Development" }
        ]}
      >
        <Select value={timeRange} onValueChange={setTimeRange}>
          <SelectTrigger className="w-32">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="7">Last 7 days</SelectItem>
            <SelectItem value="14">Last 14 days</SelectItem>
            <SelectItem value="30">Last 30 days</SelectItem>
            <SelectItem value="90">Last 90 days</SelectItem>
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
        <Button onClick={fetchDevelopmentData} variant="outline" size="sm">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-7xl space-y-6">

          {/* Character Info Header */}
          {selectedCharacter && characters.length > 0 && (
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-lg">
                      {characters.find(c => c.id === selectedCharacter)?.name || 'Character'} - Development Analytics
                    </CardTitle>
                    <CardDescription>
                      Character growth patterns, relationships, and behavioral development
                    </CardDescription>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-muted-foreground">Character ID</p>
                    <p className="text-sm font-mono">{selectedCharacter}</p>
                  </div>
                </div>
              </CardHeader>
            </Card>
          )}

      <Tabs defaultValue="insights" className="space-y-4">
        <TabsList>
          <TabsTrigger value="insights">Strategic Insights</TabsTrigger>
          <TabsTrigger value="emotions">Emotional Patterns</TabsTrigger>
          <TabsTrigger value="relationships">Relationships</TabsTrigger>
          <TabsTrigger value="habits">Habits</TabsTrigger>
          <TabsTrigger value="timeline">Timeline</TabsTrigger>
        </TabsList>

        <TabsContent value="insights" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Strategic Learning</CardTitle>
              <CardDescription>
                AI-learned patterns and optimization strategies
              </CardDescription>
            </CardHeader>
            <CardContent>
              {insights.length > 0 ? (
                <div className="space-y-4">
                  {insights.slice(0, 5).map((insight, idx) => (
                    <div key={idx} className="border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="font-semibold capitalize">{insight.pattern?.replace(/_/g, ' ')}</h3>
                        <Badge variant="secondary">
                          +{(insight.effectiveness_boost * 100).toFixed(1)}% boost
                        </Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">
                        {insight.recommendation?.replace(/_/g, ' ')}
                      </p>
                      <div className="flex items-center justify-between mt-2 text-xs text-muted-foreground">
                        <span>Applied {insight.times_applied} times</span>
                        <span>{(insight.confidence * 100).toFixed(0)}% confident</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Brain className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Strategic Insights</h3>
                  <p className="text-muted-foreground">
                    {selectedCharacter && characters.find(c => c.id === selectedCharacter)?.name 
                      ? `${characters.find(c => c.id === selectedCharacter)?.name} hasn't developed strategic insights yet.`
                      : 'No strategic learning patterns have been identified yet.'
                    }
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="emotions" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Emotion Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                {emotions?.emotion_distribution ? (
                  <div className="space-y-3">
                    {Object.entries(emotions.emotion_distribution)
                      .sort(([,a]: any, [,b]: any) => b - a)
                      .slice(0, 5)
                      .map(([emotion, count]: any) => (
                      <div key={emotion} className="flex items-center space-x-3">
                        <div className={`w-4 h-4 rounded-full ${getEmotionColor(emotion)}`}></div>
                        <div className="flex-1">
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-sm font-medium capitalize">{emotion}</span>
                            <span className="text-sm text-muted-foreground">{count}</span>
                          </div>
                          <Progress value={(count / totalEmotions) * 100} className="h-2" />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-12">
                    <Heart className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Emotional Data</h3>
                    <p className="text-muted-foreground">
                      Emotional patterns will appear as interactions are processed.
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Emotional Triggers</CardTitle>
              </CardHeader>
              <CardContent>
                {emotions?.emotional_triggers ? (
                  <div className="space-y-4">
                    <div>
                      <h4 className="text-sm font-medium mb-2 text-green-600">✅ Positive</h4>
                      <div className="space-y-1">
                        {emotions.emotional_triggers.positive_triggers?.slice(0, 3).map((trigger: string, idx: number) => (
                          <Badge key={idx} variant="secondary" className="mr-1 bg-green-100 text-green-800">
                            {trigger}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    <div>
                      <h4 className="text-sm font-medium mb-2 text-red-600">❌ Negative</h4>
                      <div className="space-y-1">
                        {emotions.emotional_triggers.negative_triggers?.slice(0, 3).map((trigger: string, idx: number) => (
                          <Badge key={idx} variant="secondary" className="mr-1 bg-red-100 text-red-800">
                            {trigger}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No trigger data available</p>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="relationships" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Social Connections</CardTitle>
              <CardDescription>
                Character's relationships and social development
              </CardDescription>
            </CardHeader>
            <CardContent>
              {relationships.length > 0 ? (
                <div className="space-y-4">
                  {relationships.slice(0, 5).map((relationship, idx) => (
                    <div key={idx} className="flex items-center space-x-4 p-3 border rounded-lg">
                      <Avatar className="h-10 w-10">
                        <AvatarFallback>
                          {relationship.other_party_id?.split('_').map((p: string) => p[0]).join('').toUpperCase() || 'U'}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <h4 className="font-medium">{relationship.other_party_id?.replace(/_/g, ' ') || 'Unknown'}</h4>
                          <div className="flex items-center space-x-2">
                            <div className="flex items-center space-x-1">
                              {Array.from({ length: getRelationshipStrength(relationship.relationship_phase) }, (_, i) => (
                                <div key={i} className="w-2 h-2 bg-primary rounded-full"></div>
                              ))}
                            </div>
                            <Badge variant="outline" className="capitalize">
                              {relationship.relationship_phase}
                            </Badge>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-4 mt-2">
                          <div>
                            <span className="text-xs text-muted-foreground">Trust: {(relationship.trust_level * 100).toFixed(0)}%</span>
                            <Progress value={relationship.trust_level * 100} className="h-1 mt-1" />
                          </div>
                          <div>
                            <span className="text-xs text-muted-foreground">{relationship.interaction_count} interactions</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Users className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Relationships</h3>
                  <p className="text-muted-foreground">
                    {selectedCharacter && characters.find(c => c.id === selectedCharacter)?.name 
                      ? `${characters.find(c => c.id === selectedCharacter)?.name} hasn't formed social connections yet.`
                      : 'No social relationships have been established yet.'
                    }
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="habits" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Behavioral Patterns</CardTitle>
              <CardDescription>
                Developed habits and routines
              </CardDescription>
            </CardHeader>
            <CardContent>
              {habits.length > 0 ? (
                <div className="space-y-4">
                  {habits.slice(0, 5).map((habit, idx) => (
                    <div key={idx} className="border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center space-x-2">
                          <div className="text-primary">{getHabitIcon(habit.behavior_type)}</div>
                          <h3 className="font-semibold capitalize">{habit.behavior_type?.replace(/_/g, ' ') || 'Unknown Habit'}</h3>
                        </div>
                        <Badge variant="secondary" className={
                          habit.strength === 'established' ? 'bg-green-100 text-green-800' :
                          habit.strength === 'developing' ? 'bg-yellow-100 text-yellow-800' :
                          'bg-blue-100 text-blue-800'
                        }>
                          {habit.strength}
                        </Badge>
                      </div>
                      <div className="grid grid-cols-3 gap-4 text-sm">
                        <div>
                          <span className="text-muted-foreground">Success Rate</span>
                          <div className="font-medium">{(habit.success_rate * 100).toFixed(0)}%</div>
                        </div>
                        <div>
                          <span className="text-muted-foreground">Days Practicing</span>
                          <div className="font-medium">{habit.days_practicing}</div>
                        </div>
                        <div>
                          <span className="text-muted-foreground">Executions</span>
                          <div className="font-medium">{habit.execution_count}</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Target className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Habits Formed</h3>
                  <p className="text-muted-foreground">
                    Behavioral patterns and habits will develop through consistent interactions.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="timeline" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Development Timeline</CardTitle>
              <CardDescription>
                Recent growth events and milestones
              </CardDescription>
            </CardHeader>
            <CardContent>
              {timeline.length > 0 ? (
                <div className="space-y-4">
                  {timeline.slice(0, 10).map((event, idx) => (
                    <div key={idx} className="flex items-start space-x-3 p-3 border rounded-lg">
                      <div className="flex-shrink-0 mt-1">
                        <div className="text-primary">{getEventIcon(event.type)}</div>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between mb-1">
                          <Badge variant="outline" className="capitalize">
                            {event.type?.replace(/_/g, ' ')}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {new Date(event.timestamp).toLocaleDateString()}
                          </span>
                        </div>
                        <p className="text-sm">{event.description}</p>
                        <div className="flex items-center mt-2">
                          <span className="text-xs text-muted-foreground">
                            Importance: {event.importance}/10
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Calendar className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Timeline Events</h3>
                  <p className="text-muted-foreground">
                    Development milestones and growth events will appear here as they occur.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
        </div>
      </div>
    </div>
  )
}