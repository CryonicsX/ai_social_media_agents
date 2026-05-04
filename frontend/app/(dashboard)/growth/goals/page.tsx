"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { 
  Target, 
  Zap, 
  AlertTriangle, 
  Clock, 
  RefreshCw, 
  Plus, 
  TrendingUp, 
  CheckCircle, 
  XCircle, 
  Calendar,
  BarChart3,
  Brain,
  Timer,
  Flame,
  ShieldAlert,
  FlaskConical,
  Link,
  ChevronDown,
  ArrowUp,
  ArrowDown,
  Activity,
  Search,
  MoreHorizontal,
  Edit,
  Trash2,
  Play,
  Pause,
  Twitter,
  Eye
} from "lucide-react"
import { 
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { useAuth } from "@/contexts/auth-context"
import { api } from "@/lib/api"
import { DashboardHeader } from "@/components/dashboard-header"
import { LineChart, Line, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, Area, AreaChart } from 'recharts'
import { toast } from "@/hooks/use-toast"

interface Goal {
  goal_id: string
  goal_type: string
  goal_description: string
  priority: string
  status: string
  platform: string
  target_metrics: any
  context: any
  created_at: string
  end_date: string | null
  progress: any
  priority_order: number
  character: {
    id: string
    name: string
    avatar: string
  }
  timeline?: {
    start_date: string
    end_date: string
    milestones: Array<{
      date: string
      title: string
      completed: boolean
    }>
  }
  okr_links?: Array<{
    objective: string
    key_results: string[]
    progress: number
  }>
  risk_signals?: Array<{
    type: 'sla_breach' | 'deadline_risk' | 'performance_drop'
    severity: 'low' | 'medium' | 'high'
    message: string
  }>
  ab_tests?: Array<{
    test_name: string
    variant_a: string
    variant_b: string
    winner: 'a' | 'b' | null
    confidence: number
    impact: string
  }>
  progress_history?: Array<{
    date: string
    value: number
  }>
  ai_feedback?: {
    current_focus: string
    next_steps: string[]
    blockers: string[]
    performance_trend: 'improving' | 'stable' | 'declining'
  }
  learning_logs?: Array<{
    timestamp: string
    insight: string
    improvement: string
    confidence: number
  }>
  success_criteria?: Array<{
    metric: string
    target: number
    current: number
    unit: string
  }>
}

export default function GoalsPage() {
  const { user } = useAuth()
  const [loading, setLoading] = useState(true)
  const [characters, setCharacters] = useState<any[]>([])
  const [goals, setGoals] = useState<Goal[]>([])
  const [expandedGoals, setExpandedGoals] = useState<string[]>([])
  
  // Filters and search
  const [searchQuery, setSearchQuery] = useState("")
  const [filterCharacter, setFilterCharacter] = useState<string>("all")
  const [filterStatus, setFilterStatus] = useState<string>("all")
  const [filterPlatform, setFilterPlatform] = useState<string>("all")
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid")

  // Create goal form
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [isCreating, setIsCreating] = useState(false)
  const [createForm, setCreateForm] = useState({
    character_id: '',
    platform: '',
    goal_prompt: '',
    priority: 'medium'
  })

  // Edit goal form
  const [showEditDialog, setShowEditDialog] = useState(false)
  const [editingGoal, setEditingGoal] = useState<Goal | null>(null)
  const [isEditing, setIsEditing] = useState(false)
  const [editForm, setEditForm] = useState({
    goal_prompt: '',
    priority: 'medium'
  })

  // View goal details
  const [showViewDialog, setShowViewDialog] = useState(false)
  const [viewingGoal, setViewingGoal] = useState<Goal | null>(null)

  // Delete goal
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [deletingGoal, setDeletingGoal] = useState<Goal | null>(null)
  const [isDeleting, setIsDeleting] = useState(false)

  // Stop goal
  const [showStopDialog, setShowStopDialog] = useState(false)
  const [stoppingGoal, setStoppingGoal] = useState<Goal | null>(null)
  const [stopReason, setStopReason] = useState('')
  const [isStopping, setIsStopping] = useState(false)

  const fetchGoalsData = async () => {
    try {
      setLoading(true)
      const [charactersRes, goalsRes] = await Promise.all([
        api.getCharacters(),
        api.getAllGoals() // Tüm karakterlerin goal'larını al
      ])

      if (charactersRes.success) {
        setCharacters(charactersRes.data || [])
      }

      if (goalsRes.success) {
        setGoals(goalsRes.data?.goals || getMockGoals())
      } else {
        setGoals(getMockGoals())
      }
    } catch (error) {
      console.error('Error fetching goals data:', error)
      setGoals(getMockGoals())
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchGoalsData()
  }, [])

  const getMockGoals = (): Goal[] => [
    {
      goal_id: "goal_001",
      goal_type: "engagement_optimization",
      goal_description: "Increase engagement rate on social media posts by optimizing content timing and interaction strategies",
      priority: "high",
      status: "active",
      platform: "twitter",
      target_metrics: { engagement_rate: 0.15, posts_per_day: 3 },
      context: {},
      created_at: "2024-01-15T00:00:00Z",
      end_date: "2024-03-15T00:00:00Z",
      progress: { percentage: 67 },
      priority_order: 3,
      character: {
        id: "char_001",
        name: "Alex Chen",
        avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Alex"
      },
      timeline: {
        start_date: "2024-01-15",
        end_date: "2024-03-15",
        milestones: [
          { date: "2024-01-30", title: "Initial Strategy Implementation", completed: true },
          { date: "2024-02-15", title: "Mid-term Review", completed: true },
          { date: "2024-03-01", title: "Performance Optimization", completed: false }
        ]
      },
      progress_history: [
        { date: "2024-01-15", value: 10 },
        { date: "2024-01-22", value: 25 },
        { date: "2024-01-29", value: 35 },
        { date: "2024-02-05", value: 45 },
        { date: "2024-02-12", value: 52 },
        { date: "2024-02-19", value: 67 }
      ],
      okr_links: [
        {
          objective: "Enhance Platform Presence",
          key_results: ["Increase followers by 25%", "Achieve 15% engagement rate", "Post 90 times per month"],
          progress: 78
        }
      ],
      risk_signals: [
        {
          type: "deadline_risk",
          severity: "medium",
          message: "Progress slower than expected for Q1 deadline"
        }
      ],
      ab_tests: [
        {
          test_name: "Morning vs Evening Posts",
          variant_a: "8 AM posting",
          variant_b: "8 PM posting",
          winner: "a",
          confidence: 85,
          impact: "+12% engagement"
        }
      ],
      ai_feedback: {
        current_focus: "Optimizing post timing based on audience analysis",
        next_steps: ["Increase visual content", "Test story formats", "Expand hashtag strategy"],
        blockers: ["Limited analytics access", "Content creation bandwidth"],
        performance_trend: "improving"
      },
      learning_logs: [
        {
          timestamp: "2024-02-19T10:00:00Z",
          insight: "Morning posts (8-9 AM) generate 23% more engagement than evening posts",
          improvement: "Shifted 70% of posts to morning schedule",
          confidence: 92
        }
      ]
    },
    {
      goal_id: "goal_002", 
      goal_type: "community_building",
      goal_description: "Build and nurture an active community through consistent engagement and value-driven interactions",
      priority: "medium",
      status: "active",
      platform: "twitter",
      target_metrics: { community_size: 500, engagement_per_member: 0.12 },
      context: {},
      created_at: "2024-01-20T00:00:00Z", 
      end_date: "2024-04-20T00:00:00Z",
      progress: { percentage: 43 },
      priority_order: 2,
      character: {
        id: "char_002",
        name: "Sarah Wilson",
        avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Sarah"
      },
      timeline: {
        start_date: "2024-01-20",
        end_date: "2024-04-20", 
        milestones: [
          { date: "2024-02-10", title: "Community Guidelines Setup", completed: true },
          { date: "2024-03-10", title: "Reach 250 Members", completed: false },
          { date: "2024-04-10", title: "Launch Member Rewards Program", completed: false }
        ]
      },
      progress_history: [
        { date: "2024-01-20", value: 5 },
        { date: "2024-01-27", value: 15 },
        { date: "2024-02-03", value: 25 },
        { date: "2024-02-10", value: 32 },
        { date: "2024-02-17", value: 43 }
      ],
      risk_signals: [
        {
          type: "performance_drop",
          severity: "low", 
          message: "Member growth rate decreased 15% this week"
        }
      ],
      ai_feedback: {
        current_focus: "Increasing member retention through value-added content",
        next_steps: ["Weekly community challenges", "Member spotlight features", "Q&A sessions"],
        blockers: ["Time zone coordination", "Content moderation workload"],
        performance_trend: "stable"
      }
    }
  ]

  const handleCreateGoal = async () => {
    if (!createForm.character_id || !createForm.platform || !createForm.goal_prompt.trim()) {
      toast({
        title: "Error",
        description: "Please select a character, platform and enter a goal prompt",
        variant: "destructive",
      })
      return
    }

    const selectedCharacter = characters.find(c => c.id === createForm.character_id)
    if (!selectedCharacter?.social_platforms?.length) {
      toast({
        title: "Error",
        description: "Selected character has no connected platforms. Please connect to a platform first.",
        variant: "destructive",
      })
      return
    }

    try {
      setIsCreating(true)
      
      const response = await api.createGoal(createForm.character_id, {
        platform: createForm.platform,
        goal_prompt: createForm.goal_prompt,
        priority: createForm.priority
      })
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Goal created successfully!",
        })
        setShowCreateDialog(false)
        setCreateForm({ 
          character_id: '', 
          platform: '', 
          goal_prompt: '', 
          priority: 'medium'
        })
        await fetchGoalsData()
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to create goal",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error creating goal:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsCreating(false)
    }
  }

  const handleEditGoal = (goal: Goal) => {
    setEditingGoal(goal)
    setEditForm({
      goal_prompt: goal.goal_description,
      priority: goal.priority
    })
    setShowEditDialog(true)
  }

  const handleSaveEdit = async () => {
    if (!editingGoal || !editForm.goal_prompt.trim()) {
      toast({
        title: "Error",
        description: "Please enter a goal prompt",
        variant: "destructive",
      })
      return
    }

    try {
      setIsEditing(true)
      
      const response = await api.updateGoal(editingGoal.character.id, editingGoal.goal_id, {
        goal_prompt: editForm.goal_prompt,
        priority: editForm.priority
      })
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Goal updated successfully!",
        })
        setShowEditDialog(false)
        setEditingGoal(null)
        await fetchGoalsData()
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to update goal",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error updating goal:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsEditing(false)
    }
  }

  const handleToggleGoal = async (goal: Goal) => {
    try {
      let response
      if (goal.status === 'active') {
        response = await api.pauseGoal(goal.character_id, goal.goal_id)
      } else if (goal.status === 'paused') {
        response = await api.resumeGoal(goal.character_id, goal.goal_id)
      } else {
        toast({
          title: "Info",
          description: "Completed or stopped goals cannot be reactivated",
        })
        return
      }
      
      if (response.success) {
        toast({
          title: "Success",
          description: `Goal ${goal.status === 'active' ? 'paused' : 'resumed'} successfully!`,
        })
        await fetchGoalsData()
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to update goal status",
          variant: "destructive",
        })
      }
    } catch (err) {
      console.error('Error toggling goal:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    }
  }

  const handleStopGoal = async () => {
    if (!stoppingGoal) return

    try {
      setIsStopping(true)
      
      const response = await api.stopGoal(stoppingGoal.character_id, stoppingGoal.goal_id, stopReason || undefined)
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Goal stopped successfully!",
        })
        setShowStopDialog(false)
        setStoppingGoal(null)
        setStopReason('')
        await fetchGoalsData()
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to stop goal",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error stopping goal:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsStopping(false)
    }
  }

  const handleDeleteGoal = async () => {
    if (!deletingGoal) return

    try {
      setIsDeleting(true)
      
      const response = await api.deleteGoal(deletingGoal.character_id, deletingGoal.goal_id)
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Goal deleted successfully!",
        })
        setShowDeleteDialog(false)
        setDeletingGoal(null)
        await fetchGoalsData()
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to delete goal",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error deleting goal:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsDeleting(false)
    }
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform.toLowerCase()) {
      case 'twitter':
        return <Twitter className="h-3 w-3" />
      default:
        return <Target className="h-3 w-3" />
    }
  }

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'border-muted-foreground/30 text-muted-foreground'
      case 'medium': return 'border-muted-foreground/30 text-muted-foreground'
      case 'low': return 'border-muted-foreground/30 text-muted-foreground'
      default: return 'border-muted-foreground/30 text-muted-foreground'
    }
  }

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'improving': return <ArrowUp className="h-3 w-3 text-green-600" />
      case 'declining': return <ArrowDown className="h-3 w-3 text-red-600" />
      default: return <Activity className="h-3 w-3 text-muted-foreground" />
    }
  }

  const getDaysRemaining = (endDate: string) => {
    const days = Math.ceil((new Date(endDate).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
    return days > 0 ? days : 0
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric', 
      month: 'short', 
      day: 'numeric'
    })
  }

  const getProgressHistory = (goal: Goal) => {
    // Generate mock progress history based on milestones
    const startDate = new Date(goal.started_at)
    const currentDate = new Date()
    const daysPassed = Math.floor((currentDate.getTime() - startDate.getTime()) / (24 * 60 * 60 * 1000))
    
    const history = []
    for (let i = 0; i <= Math.min(daysPassed, 30); i += 7) {
      const date = new Date(startDate.getTime() + i * 24 * 60 * 60 * 1000)
      const progress = Math.min(goal.progress_score * 100 * (i / 30), goal.progress_score * 100)
      history.push({
        date: date.toISOString().split('T')[0],
        value: Math.round(progress)
      })
    }
    return history
  }

  // Filter goals based on search and filters
  const filteredGoals = goals.filter(goal => 
    (goal.goal_description.toLowerCase().includes(searchQuery.toLowerCase()) ||
     goal.character.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
     goal.goal_type.toLowerCase().includes(searchQuery.toLowerCase())) &&
    (filterCharacter === "all" || goal.character.id === filterCharacter) &&
    (filterStatus === "all" || goal.status === filterStatus) &&
    (filterPlatform === "all" || goal.platform === filterPlatform)
  )

  const activeGoals = filteredGoals.filter(goal => goal.status === 'active')
  const pausedGoals = filteredGoals.filter(goal => goal.status === 'paused')
  const completedGoals = filteredGoals.filter(goal => goal.status === 'completed')
  const stoppedGoals = filteredGoals.filter(goal => goal.status === 'stopped')

  if (loading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Growth", href: "/growth" },
            { title: "Goals" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-7xl space-y-6">
            <div className="flex items-center justify-center h-96">
              <div className="text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
                <p className="text-muted-foreground">Loading goals data...</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <TooltipProvider>
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Growth", href: "/growth" },
            { title: "Goals Management" }
          ]}
        >
          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button size="sm" className="h-8 gap-1">
                <Plus className="h-4 w-4" />
                <span>New Goal</span>
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create Goal</DialogTitle>
                <DialogDescription>
                  Create a new growth goal for one of your characters on a specific platform.
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="character">Character</Label>
                  <Select 
                    value={createForm.character_id} 
                    onValueChange={(value) => {
                      setCreateForm({...createForm, character_id: value, platform: ''})
                    }}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select a character" />
                    </SelectTrigger>
                    <SelectContent>
                      {characters.map((character) => (
                        <SelectItem key={character.id} value={character.id}>
                          <div className="flex items-center justify-between w-full">
                            <span>{character.name}</span>
                            {character.social_platforms?.length ? (
                              <span className="text-xs text-muted-foreground ml-2">
                                ({character.social_platforms.length} platform{character.social_platforms.length > 1 ? 's' : ''})
                              </span>
                            ) : (
                              <span className="text-xs text-red-500 ml-2">(No platforms)</span>
                            )}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="platform">Platform</Label>
                  {(() => {
                    const selectedCharacter = characters.find(c => c.id === createForm.character_id)
                    const availablePlatforms = selectedCharacter?.social_platforms || []
                    
                    if (!createForm.character_id) {
                      return (
                        <div className="p-3 border rounded-md bg-muted/20">
                          <p className="text-sm text-muted-foreground">Please select a character first</p>
                        </div>
                      )
                    }
                    
                    if (!availablePlatforms.length) {
                      return (
                        <div className="p-3 border rounded-md bg-red-50 dark:bg-red-950/20 border-red-200">
                          <p className="text-sm text-red-600 mb-2">No connected platforms found</p>
                          <p className="text-xs text-muted-foreground">
                            This character needs to be connected to a social platform before creating goals.
                          </p>
                        </div>
                      )
                    }
                    
                    return (
                      <Select 
                        value={createForm.platform} 
                        onValueChange={(value) => setCreateForm({...createForm, platform: value})}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select a platform" />
                        </SelectTrigger>
                        <SelectContent>
                          {availablePlatforms.map((platform) => (
                            <SelectItem key={platform} value={platform}>
                              <div className="flex items-center gap-2">
                                {getPlatformIcon(platform)}
                                <span className="capitalize">{platform}</span>
                              </div>
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )
                  })()}
                </div>
                <div>
                  <Label htmlFor="priority">Priority</Label>
                  <Select 
                    value={createForm.priority} 
                    onValueChange={(value) => setCreateForm({...createForm, priority: value})}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="low">Low</SelectItem>
                      <SelectItem value="medium">Medium</SelectItem>
                      <SelectItem value="high">High</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="goal_prompt">Goal Prompt</Label>
                  <Textarea
                    id="goal_prompt"
                    placeholder="Describe what you want to achieve with this goal..."
                    value={createForm.goal_prompt}
                    onChange={(e) => setCreateForm({...createForm, goal_prompt: e.target.value})}
                    rows={4}
                  />
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                  Cancel
                </Button>
                <Button onClick={handleCreateGoal} disabled={isCreating}>
                  {isCreating ? "Creating..." : "Create Goal"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </DashboardHeader>

        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-7xl space-y-6">

            {/* Search and Filters */}
            <div className="flex flex-col gap-4 md:flex-row md:items-center">
              <div className="relative flex-1 md:max-w-sm">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search goals..."
                  className="pl-8"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <div className="flex items-center gap-2">
                <Select value={filterCharacter} onValueChange={setFilterCharacter}>
                  <SelectTrigger className="w-[180px]">
                    <SelectValue placeholder="All Characters" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Characters</SelectItem>
                    {characters.map((character) => (
                      <SelectItem key={character.id} value={character.id}>
                        {character.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Select value={filterPlatform} onValueChange={setFilterPlatform}>
                  <SelectTrigger className="w-[150px]">
                    <SelectValue placeholder="All Platforms" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Platforms</SelectItem>
                    <SelectItem value="twitter">Twitter</SelectItem>
                    <SelectItem value="instagram">Instagram</SelectItem>
                    <SelectItem value="linkedin">LinkedIn</SelectItem>
                  </SelectContent>
                </Select>
                <Select value={filterStatus} onValueChange={setFilterStatus}>
                  <SelectTrigger className="w-[150px]">
                    <SelectValue placeholder="All Status" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Status</SelectItem>
                    <SelectItem value="active">Active</SelectItem>
                    <SelectItem value="paused">Paused</SelectItem>
                    <SelectItem value="completed">Completed</SelectItem>
                    <SelectItem value="stopped">Stopped</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Key Metrics Overview */}
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Total Active</CardTitle>
                  <Target className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{activeGoals.length}</div>
                  <p className="text-xs text-muted-foreground">Currently pursuing</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">High Priority</CardTitle>
                  <AlertTriangle className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {activeGoals.filter(goal => goal.priority === 'high').length}
                  </div>
                  <p className="text-xs text-muted-foreground">Urgent goals</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">At Risk</CardTitle>
                  <ShieldAlert className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {activeGoals.filter(goal => goal.risk_factors && goal.risk_factors.length > 0).length}
                  </div>
                  <p className="text-xs text-muted-foreground">Needs attention</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Avg Progress</CardTitle>
                  <BarChart3 className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {activeGoals.length > 0 
                      ? Math.round(activeGoals.reduce((sum, goal) => sum + (goal.progress_score * 100), 0) / activeGoals.length)
                      : 0}%
                  </div>
                  <p className="text-xs text-muted-foreground">Overall completion</p>
                </CardContent>
              </Card>
            </div>

            {/* Goals List */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Goals ({filteredGoals.length})</h2>
                <div className="flex items-center gap-2">
                  <Tabs defaultValue="grid" onValueChange={(value) => setViewMode(value as "grid" | "list")}>
                    <TabsList className="grid w-16 grid-cols-2">
                      <TabsTrigger value="grid" className="px-3">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
                          <rect width="7" height="7" x="3" y="3" rx="1" />
                          <rect width="7" height="7" x="14" y="3" rx="1" />
                          <rect width="7" height="7" x="14" y="14" rx="1" />
                          <rect width="7" height="7" x="3" y="14" rx="1" />
                        </svg>
                      </TabsTrigger>
                      <TabsTrigger value="list" className="px-3">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
                          <line x1="8" x2="21" y1="6" y2="6" />
                          <line x1="8" x2="21" y1="12" y2="12" />
                          <line x1="8" x2="21" y1="18" y2="18" />
                          <line x1="3" x2="3.01" y1="6" y2="6" />
                          <line x1="3" x2="3.01" y1="12" y2="12" />
                          <line x1="3" x2="3.01" y1="18" y2="18" />
                        </svg>
                      </TabsTrigger>
                    </TabsList>
                  </Tabs>
                </div>
              </div>

              {filteredGoals.length > 0 ? (
                viewMode === "grid" ? (
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {filteredGoals.map((goal) => (
                      <Card key={goal.goal_id} className="overflow-hidden">
                        <CardHeader className="p-4">
                          <div className="flex items-start justify-between">
                            <div className="space-y-1">
                              <CardTitle className="text-base">
                                {goal.goal_type.replace(/_/g, ' ').split(' ').map(word => 
                                  word.charAt(0).toUpperCase() + word.slice(1)
                                ).join(' ')}
                              </CardTitle>
                              <CardDescription className="flex items-center gap-2">
                                <Avatar className="h-5 w-5">
                                  <AvatarImage src={goal.character.avatar} alt={goal.character.name} />
                                  <AvatarFallback>{goal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                                </Avatar>
                                <span>{goal.character.name}</span>
                              </CardDescription>
                            </div>
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" size="icon" className="h-8 w-8">
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuItem onClick={() => setViewingGoal(goal) || setShowViewDialog(true)}>
                                  <Eye className="mr-2 h-4 w-4" />
                                  View Details
                                </DropdownMenuItem>
                                <DropdownMenuItem onClick={() => handleEditGoal(goal)}>
                                  <Edit className="mr-2 h-4 w-4" />
                                  Edit Goal
                                </DropdownMenuItem>
                                <DropdownMenuSeparator />
                                {goal.status === 'active' && (
                                  <DropdownMenuItem onClick={() => handleToggleGoal(goal)}>
                                    <Pause className="mr-2 h-4 w-4" />
                                    Pause Goal
                                  </DropdownMenuItem>
                                )}
                                {goal.status === 'paused' && (
                                  <DropdownMenuItem onClick={() => handleToggleGoal(goal)}>
                                    <Play className="mr-2 h-4 w-4" />
                                    Resume Goal
                                  </DropdownMenuItem>
                                )}
                                {(goal.status === 'active' || goal.status === 'paused') && (
                                  <DropdownMenuItem 
                                    className="text-orange-600" 
                                    onClick={() => {
                                      setStoppingGoal(goal)
                                      setShowStopDialog(true)
                                    }}
                                  >
                                    <XCircle className="mr-2 h-4 w-4" />
                                    Stop Goal
                                  </DropdownMenuItem>
                                )}
                                <DropdownMenuSeparator />
                                <DropdownMenuItem 
                                  className="text-destructive" 
                                  onClick={() => {
                                    setDeletingGoal(goal)
                                    setShowDeleteDialog(true)
                                  }}
                                >
                                  <Trash2 className="mr-2 h-4 w-4" />
                                  Delete Goal
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </div>
                        </CardHeader>
                        <CardContent className="p-4 pt-0">
                          <div className="flex flex-wrap gap-2 mb-3">
                            <Badge variant={goal.status === "active" ? "default" : "outline"}>
                              {goal.status}
                            </Badge>
                            <Badge variant="outline" className="flex items-center gap-1">
                              {getPlatformIcon(goal.platform)}
                              <span>{goal.platform}</span>
                            </Badge>
                            <Badge variant="outline" className={`${getPriorityColor(goal.priority)} text-xs`}>
                              {goal.priority}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
                            {goal.goal_description}
                          </p>
                          <Separator className="my-3" />
                          <div className="space-y-2">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">Progress</span>
                              <span className="text-muted-foreground">{Math.round(goal.progress_score * 100)}%</span>
                            </div>
                            <Progress value={goal.progress_score * 100} className="h-1.5 bg-muted/30" />
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-muted-foreground">Created:</span>
                              <span className="text-muted-foreground">{new Date(goal.created_at).toLocaleDateString()}</span>
                            </div>
                            {goal.expires_at && (
                              <div className="flex items-center justify-between text-xs">
                                <span className="text-muted-foreground">Days left:</span>
                                <span className="text-muted-foreground">{getDaysRemaining(goal.expires_at)}</span>
                              </div>
                            )}
                          </div>
                        </CardContent>
                        <CardContent className="flex justify-between border-t p-4">
                          {goal.status === 'active' && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleToggleGoal(goal)}
                            >
                              <Pause className="mr-2 h-4 w-4" />
                              Pause
                            </Button>
                          )}
                          {goal.status === 'paused' && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleToggleGoal(goal)}
                            >
                              <Play className="mr-2 h-4 w-4" />
                              Resume
                            </Button>
                          )}
                          {(goal.status === 'completed' || goal.status === 'stopped') && (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled
                            >
                              <CheckCircle className="mr-2 h-4 w-4" />
                              {goal.status === 'completed' ? 'Completed' : 'Stopped'}
                            </Button>
                          )}
                          <Button 
                            size="sm" 
                            variant="outline" 
                            onClick={() => setViewingGoal(goal) || setShowViewDialog(true)}
                          >
                            <Eye className="mr-2 h-4 w-4" />
                            View Details
                          </Button>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-lg border">
                    <div className="flex flex-col">
                      {filteredGoals.map((goal) => (
                        <div key={goal.goal_id} className="flex items-center justify-between border-b p-4 last:border-0">
                          <div className="flex items-center gap-4">
                            <Avatar className="h-10 w-10">
                              <AvatarImage src={goal.character.avatar} alt={goal.character.name} />
                              <AvatarFallback>{goal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                            </Avatar>
                            <div>
                              <div className="font-medium">
                                {goal.goal_type.replace(/_/g, ' ').split(' ').map(word => 
                                  word.charAt(0).toUpperCase() + word.slice(1)
                                ).join(' ')}
                              </div>
                              <div className="text-sm text-muted-foreground">{goal.character.name}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-4">
                            <div className="hidden md:flex items-center gap-2">
                              <Badge variant={goal.status === "active" ? "default" : "outline"}>
                                {goal.status}
                              </Badge>
                              <Badge variant="outline" className="flex items-center gap-1">
                                {getPlatformIcon(goal.platform)}
                                <span>{goal.platform}</span>
                              </Badge>
                              <Badge variant="outline" className={`${getPriorityColor(goal.priority)} text-xs`}>
                                {goal.priority}
                              </Badge>
                            </div>
                            <div className="hidden md:block text-xs text-muted-foreground">
                              {Math.round(goal.progress_score * 100)}% complete
                            </div>
                            <div className="flex items-center gap-2">
                              {goal.status === 'active' && (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  className="h-8"
                                  onClick={() => handleToggleGoal(goal)}
                                >
                                  <Pause className="mr-2 h-4 w-4" />
                                  Pause
                                </Button>
                              )}
                              {goal.status === 'paused' && (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  className="h-8"
                                  onClick={() => handleToggleGoal(goal)}
                                >
                                  <Play className="mr-2 h-4 w-4" />
                                  Resume
                                </Button>
                              )}
                              {(goal.status === 'completed' || goal.status === 'stopped') && (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  className="h-8"
                                  disabled
                                >
                                  <CheckCircle className="mr-2 h-4 w-4" />
                                  {goal.status === 'completed' ? 'Done' : 'Stopped'}
                                </Button>
                              )}
                              <Button 
                                variant="outline" 
                                size="sm" 
                                className="h-8" 
                                onClick={() => setViewingGoal(goal) || setShowViewDialog(true)}
                              >
                                <Eye className="mr-2 h-4 w-4" />
                                View
                              </Button>
                              <DropdownMenu>
                                <DropdownMenuTrigger asChild>
                                  <Button variant="ghost" size="icon" className="h-8 w-8">
                                    <MoreHorizontal className="h-4 w-4" />
                                  </Button>
                                </DropdownMenuTrigger>
                                <DropdownMenuContent align="end">
                                  <DropdownMenuItem onClick={() => handleEditGoal(goal)}>
                                    <Edit className="mr-2 h-4 w-4" />
                                    Edit Goal
                                  </DropdownMenuItem>
                                  <DropdownMenuSeparator />
                                  {(goal.status === 'active' || goal.status === 'paused') && (
                                    <DropdownMenuItem 
                                      className="text-orange-600" 
                                      onClick={() => {
                                        setStoppingGoal(goal)
                                        setShowStopDialog(true)
                                      }}
                                    >
                                      <XCircle className="mr-2 h-4 w-4" />
                                      Stop Goal
                                    </DropdownMenuItem>
                                  )}
                                  <DropdownMenuSeparator />
                                  <DropdownMenuItem 
                                    className="text-destructive" 
                                    onClick={() => {
                                      setDeletingGoal(goal)
                                      setShowDeleteDialog(true)
                                    }}
                                  >
                                    <Trash2 className="mr-2 h-4 w-4" />
                                    Delete Goal
                                  </DropdownMenuItem>
                                </DropdownMenuContent>
                              </DropdownMenu>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )
              ) : (
                <Card>
                  <CardContent className="text-center py-12">
                    <Target className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-muted-foreground mb-2">No Goals Found</h3>
                    <p className="text-muted-foreground mb-4">
                      {searchQuery || filterCharacter !== "all" || filterStatus !== "all" || filterPlatform !== "all"
                        ? "Try adjusting your search or filters"
                        : "Get started by creating your first goal"
                      }
                    </p>
                    <Button onClick={() => setShowCreateDialog(true)}>
                      <Plus className="h-4 w-4 mr-2" />
                      Create Goal
                    </Button>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        </div>

        {/* Stop Goal Dialog */}
        <Dialog open={showStopDialog} onOpenChange={setShowStopDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Stop Goal</DialogTitle>
              <DialogDescription>
                Stop this goal permanently. This will end the goal and mark it as stopped.
              </DialogDescription>
            </DialogHeader>
            {stoppingGoal && (
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <Avatar className="h-10 w-10">
                    <AvatarImage src={stoppingGoal.character.avatar} alt={stoppingGoal.character.name} />
                    <AvatarFallback>{stoppingGoal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div>
                    <div className="font-medium">
                      {stoppingGoal.goal_type.replace(/_/g, ' ').split(' ').map(word => 
                        word.charAt(0).toUpperCase() + word.slice(1)
                      ).join(' ')}
                    </div>
                    <div className="text-sm text-muted-foreground">{stoppingGoal.character.name}</div>
                  </div>
                </div>
                <div>
                  <Label htmlFor="stop_reason">Reason (Optional)</Label>
                  <Textarea
                    id="stop_reason"
                    placeholder="Enter reason for stopping this goal..."
                    value={stopReason}
                    onChange={(e) => setStopReason(e.target.value)}
                    rows={3}
                  />
                </div>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowStopDialog(false)}>
                Cancel
              </Button>
              <Button variant="destructive" onClick={handleStopGoal} disabled={isStopping}>
                {isStopping ? "Stopping..." : "Stop Goal"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Delete Confirmation Dialog */}
        <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Delete Goal</DialogTitle>
              <DialogDescription>
                Are you sure you want to delete this goal? This action cannot be undone.
              </DialogDescription>
            </DialogHeader>
            {deletingGoal && (
              <div className="py-4">
                <div className="flex items-center gap-3">
                  <Avatar className="h-10 w-10">
                    <AvatarImage src={deletingGoal.character.avatar} alt={deletingGoal.character.name} />
                    <AvatarFallback>{deletingGoal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div>
                    <div className="font-medium">
                      {deletingGoal.goal_type.replace(/_/g, ' ').split(' ').map(word => 
                        word.charAt(0).toUpperCase() + word.slice(1)
                      ).join(' ')}
                    </div>
                    <div className="text-sm text-muted-foreground">{deletingGoal.character.name}</div>
                  </div>
                </div>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowDeleteDialog(false)}>
                Cancel
              </Button>
              <Button variant="destructive" onClick={handleDeleteGoal} disabled={isDeleting}>
                {isDeleting ? "Deleting..." : "Delete"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Edit Goal Dialog */}
        <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Edit Goal</DialogTitle>
              <DialogDescription>
                Update the goal details and settings.
              </DialogDescription>
            </DialogHeader>
            {editingGoal && (
              <div className="space-y-4">
                <div className="flex items-center gap-3 p-3 bg-muted/30 rounded-lg">
                  <Avatar className="h-10 w-10">
                    <AvatarImage src={editingGoal.character.avatar} alt={editingGoal.character.name} />
                    <AvatarFallback>{editingGoal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div>
                    <div className="font-medium">{editingGoal.character.name}</div>
                    <div className="text-sm text-muted-foreground">
                      {editingGoal.platform} • {editingGoal.goal_type.replace(/_/g, ' ')}
                    </div>
                  </div>
                </div>
                <div>
                  <Label htmlFor="edit_priority">Priority</Label>
                  <Select 
                    value={editForm.priority} 
                    onValueChange={(value) => setEditForm({...editForm, priority: value})}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="low">Low</SelectItem>
                      <SelectItem value="medium">Medium</SelectItem>
                      <SelectItem value="high">High</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="edit_goal_prompt">Goal Prompt</Label>
                  <Textarea
                    id="edit_goal_prompt"
                    value={editForm.goal_prompt}
                    onChange={(e) => setEditForm({...editForm, goal_prompt: e.target.value})}
                    rows={4}
                  />
                </div>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowEditDialog(false)}>
                Cancel
              </Button>
              <Button onClick={handleSaveEdit} disabled={isEditing}>
                {isEditing ? "Saving..." : "Save Changes"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* View Goal Details Dialog */}
        <Dialog open={showViewDialog} onOpenChange={setShowViewDialog}>
          <DialogContent className="max-w-4xl max-h-[85vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Goal Details</DialogTitle>
              <DialogDescription>
                View comprehensive goal information and progress tracking.
              </DialogDescription>
            </DialogHeader>
            {viewingGoal && (
              <div className="space-y-4">
                {/* Goal Header */}
                <div className="flex items-center gap-3 p-4 bg-muted/30 rounded-lg">
                  <Avatar className="h-12 w-12">
                    <AvatarImage src={viewingGoal.character.avatar} alt={viewingGoal.character.name} />
                    <AvatarFallback>{viewingGoal.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div className="flex-1">
                    <div className="font-medium text-lg">
                      {viewingGoal.goal_type.replace(/_/g, ' ').split(' ').map(word => 
                        word.charAt(0).toUpperCase() + word.slice(1)
                      ).join(' ')}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      {viewingGoal.character.name} • {viewingGoal.platform}
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Badge variant={viewingGoal.status === "active" ? "default" : "outline"}>
                      {viewingGoal.status}
                    </Badge>
                    <Badge variant="outline" className={`${getPriorityColor(viewingGoal.priority)} text-xs`}>
                      {viewingGoal.priority}
                    </Badge>
                  </div>
                </div>

                <Tabs defaultValue="overview" className="w-full">
                  <TabsList className="grid w-full grid-cols-5">
                    <TabsTrigger value="overview">Overview</TabsTrigger>
                    <TabsTrigger value="strategy">Strategy</TabsTrigger>
                    <TabsTrigger value="metrics">Metrics</TabsTrigger>
                    <TabsTrigger value="progress">Progress</TabsTrigger>
                    <TabsTrigger value="timeline">Timeline</TabsTrigger>
                  </TabsList>

                  <TabsContent value="overview" className="space-y-6 mt-4">
                    <div className="grid gap-6 md:grid-cols-2">
                      {/* Goal Details Card */}
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Target className="h-4 w-4 text-primary" />
                            Goal Details
                          </CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div>
                            <h5 className="text-sm font-medium mb-2">Goal Description</h5>
                            <p className="text-sm text-muted-foreground p-3 bg-muted/30 rounded-md leading-relaxed">
                              {viewingGoal.goal_description}
                            </p>
                          </div>

                          {viewingGoal.original_prompt && (
                            <div>
                              <h5 className="text-sm font-medium mb-2">Original Prompt</h5>
                              <p className="text-sm text-muted-foreground p-3 bg-muted/30 rounded-md leading-relaxed italic">
                                "{viewingGoal.original_prompt}"
                              </p>
                            </div>
                          )}
                          
                          <div className="grid grid-cols-3 gap-4">
                            <div className="p-3 bg-muted/20 rounded-md">
                              <div className="text-xs text-muted-foreground mb-1">Platform</div>
                              <div className="flex items-center gap-1">
                                {getPlatformIcon(viewingGoal.platform)}
                                <span className="text-sm font-medium capitalize">{viewingGoal.platform}</span>
                              </div>
                            </div>
                            <div className="p-3 bg-muted/20 rounded-md">
                              <div className="text-xs text-muted-foreground mb-1">Priority</div>
                              <div className="text-sm font-medium capitalize">{viewingGoal.priority}</div>
                            </div>
                            <div className="p-3 bg-muted/20 rounded-md">
                              <div className="text-xs text-muted-foreground mb-1">Type</div>
                              <div className="text-sm font-medium capitalize">{viewingGoal.goal_type.replace('_', ' ')}</div>
                            </div>
                          </div>

                          <div>
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-sm font-medium">Current Progress</span>
                              <span className="text-lg font-bold text-primary">{Math.round(viewingGoal.progress_score * 100)}%</span>
                            </div>
                            <Progress value={viewingGoal.progress_score * 100} className="h-3" />
                            <div className="flex justify-between text-xs text-muted-foreground mt-1">
                              <span>Started: {formatDate(viewingGoal.started_at)}</span>
                              <span>Target: {formatDate(viewingGoal.expires_at)}</span>
                            </div>
                          </div>

                          {viewingGoal.context?.product_focus && (
                            <div>
                              <h5 className="text-sm font-medium mb-2">Product Focus</h5>
                              <p className="text-sm text-muted-foreground p-3 bg-muted/20 rounded-md">
                                {viewingGoal.context.product_focus}
                              </p>
                            </div>
                          )}

                          {viewingGoal.context?.target_audience && (
                            <div>
                              <h5 className="text-sm font-medium mb-2">Target Audience</h5>
                              <p className="text-sm text-muted-foreground">
                                {viewingGoal.context.target_audience}
                              </p>
                            </div>
                          )}
                        </CardContent>
                      </Card>

                      {/* Key Information Card */}
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <BarChart3 className="h-4 w-4 text-primary" />
                            Key Information
                          </CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="grid grid-cols-2 gap-4">
                            <div className="text-center p-3 border rounded-md">
                              <div className="text-2xl font-bold text-foreground">
                                {viewingGoal.milestones?.length || 0}
                              </div>
                              <div className="text-xs font-medium">Milestones</div>
                              <div className="text-xs text-muted-foreground">Total</div>
                            </div>
                            <div className="text-center p-3 border rounded-md">
                              <div className="text-2xl font-bold text-foreground">
                                {getDaysRemaining(viewingGoal.expires_at)}
                              </div>
                              <div className="text-xs font-medium">Days</div>
                              <div className="text-xs text-muted-foreground">Remaining</div>
                            </div>
                          </div>

                          {viewingGoal.llm_generated && (
                            <div className="p-3 border rounded-md">
                              <div className="flex items-center gap-2">
                                <Brain className="h-4 w-4 text-muted-foreground" />
                                <span className="text-sm font-medium">AI Generated Goal</span>
                              </div>
                              <p className="text-xs text-muted-foreground mt-1">This goal was created using AI planning and optimization</p>
                            </div>
                          )}

                          {/* Timeline Info */}
                          <div>
                            <h5 className="text-sm font-medium mb-2">Timeline</h5>
                            <div className="space-y-2">
                              <div className="flex justify-between text-sm">
                                <span className="text-muted-foreground">Created</span>
                                <span>{formatDate(viewingGoal.created_at)}</span>
                              </div>
                              <div className="flex justify-between text-sm">
                                <span className="text-muted-foreground">Started</span>
                                <span>{formatDate(viewingGoal.started_at)}</span>
                              </div>
                              <div className="flex justify-between text-sm">
                                <span className="text-muted-foreground">Expires</span>
                                <span>{formatDate(viewingGoal.expires_at)}</span>
                              </div>
                              <div className="flex justify-between text-sm">
                                <span className="text-muted-foreground">Last Updated</span>
                                <span>{formatDate(viewingGoal.updated_at)}</span>
                              </div>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    </div>

                    {/* Key Messages & Values */}
                    {viewingGoal.context?.key_messages && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Target className="h-4 w-4 text-primary" />
                            Key Messages
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {viewingGoal.context.key_messages.map((message, idx) => (
                              <div key={idx} className="flex items-start gap-2 p-3 border rounded-md">
                                <div className="w-1.5 h-1.5 bg-foreground rounded-full flex-shrink-0 mt-2"></div>
                                <span className="text-sm">{message}</span>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Core Values */}
                    {viewingGoal.context?.core_values && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <ShieldAlert className="h-4 w-4 text-primary" />
                            Core Values
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid gap-2 md:grid-cols-2">
                            {viewingGoal.context.core_values.map((value, idx) => (
                              <div key={idx} className="flex items-center gap-2 p-2 border rounded-md">
                                <div className="w-2 h-2 bg-muted-foreground rounded-full flex-shrink-0"></div>
                                <span className="text-sm">{value}</span>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>

                  <TabsContent value="strategy" className="space-y-4 mt-4">
                    {/* Content Strategy */}
                    {viewingGoal.strategy && (
                      <div className="grid gap-6 md:grid-cols-2">
                        {/* Content Themes */}
                        <Card>
                          <CardHeader className="pb-3">
                            <CardTitle className="text-base flex items-center gap-2">
                              <Brain className="h-4 w-4 text-primary" />
                              Content Themes
                            </CardTitle>
                          </CardHeader>
                          <CardContent>
                            <div className="space-y-2">
                              {viewingGoal.strategy.content_themes?.map((theme, idx) => (
                                <div key={idx} className="p-3 border rounded-md">
                                  <span className="text-sm">{theme}</span>
                                </div>
                              ))}
                            </div>
                          </CardContent>
                        </Card>

                        {/* Hashtag Strategy */}
                        <Card>
                          <CardHeader className="pb-3">
                            <CardTitle className="text-base flex items-center gap-2">
                              <Twitter className="h-4 w-4 text-primary" />
                              Hashtag Strategy
                            </CardTitle>
                          </CardHeader>
                          <CardContent>
                            <div className="flex flex-wrap gap-2">
                              {viewingGoal.strategy.hashtag_strategy?.map((hashtag, idx) => (
                                <Badge key={idx} variant="outline">
                                  {hashtag}
                                </Badge>
                              ))}
                            </div>
                          </CardContent>
                        </Card>

                        {/* Tone & Style */}
                        <Card>
                          <CardHeader className="pb-3">
                            <CardTitle className="text-base flex items-center gap-2">
                              <Edit className="h-4 w-4 text-primary" />
                              Tone & Style
                            </CardTitle>
                          </CardHeader>
                          <CardContent>
                            <p className="text-sm text-muted-foreground p-3 bg-muted/30 rounded-md leading-relaxed">
                              {viewingGoal.strategy.tone_and_style}
                            </p>
                          </CardContent>
                        </Card>

                        {/* Posting Frequency */}
                        <Card>
                          <CardHeader className="pb-3">
                            <CardTitle className="text-base flex items-center gap-2">
                              <Clock className="h-4 w-4 text-primary" />
                              Posting Frequency
                            </CardTitle>
                          </CardHeader>
                          <CardContent>
                            <p className="text-sm text-muted-foreground p-3 border rounded-md">
                              {viewingGoal.strategy.posting_frequency}
                            </p>
                          </CardContent>
                        </Card>
                      </div>
                    )}

                    {/* Engagement Tactics */}
                    {viewingGoal.strategy?.engagement_tactics && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Activity className="h-4 w-4 text-primary" />
                            Engagement Tactics
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {viewingGoal.strategy.engagement_tactics.map((tactic, idx) => (
                              <div key={idx} className="flex items-start gap-2 p-3 border rounded-md">
                                <div className="w-1.5 h-1.5 bg-foreground rounded-full flex-shrink-0 mt-2"></div>
                                <span className="text-sm">{tactic}</span>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Content Mix */}
                    {viewingGoal.strategy?.content_mix && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <BarChart3 className="h-4 w-4 text-primary" />
                            Content Mix Distribution
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid grid-cols-2 gap-4">
                            {Object.entries(viewingGoal.strategy.content_mix).map(([type, percentage]) => (
                              <div key={type} className="text-center p-3 border rounded-md">
                                <div className="text-2xl font-bold">
                                  {percentage}%
                                </div>
                                <div className="text-xs font-medium capitalize text-muted-foreground">
                                  {type.replace('_', ' ')}
                                </div>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>

                  <TabsContent value="metrics" className="space-y-4 mt-4">
                    {/* Target Metrics */}
                    {viewingGoal.target_metrics && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Target className="h-4 w-4 text-primary" />
                            Target Metrics
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid gap-4 md:grid-cols-3">
                            {Object.entries(viewingGoal.target_metrics).map(([key, value]) => (
                              <div key={key} className="text-center p-4 border rounded-lg">
                                <div className="text-2xl font-bold">
                                  {typeof value === 'number' ? value.toLocaleString() : value}
                                </div>
                                <div className="text-xs font-medium text-muted-foreground capitalize">
                                  {key.replace('_', ' ')}
                                </div>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Completion Criteria */}
                    {viewingGoal.completion_criteria && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <CheckCircle className="h-4 w-4 text-primary" />
                            Completion Criteria
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid gap-4 md:grid-cols-3">
                            {Object.entries(viewingGoal.completion_criteria).map(([key, value]) => (
                              <div key={key} className="text-center p-4 border rounded-lg bg-muted/20">
                                <div className="text-2xl font-bold">
                                  {typeof value === 'number' ? value.toLocaleString() : value}
                                </div>
                                <div className="text-xs font-medium text-muted-foreground capitalize">
                                  Min {key.replace('min_', '').replace('_', ' ')}
                                </div>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Success Indicators */}
                    {viewingGoal.success_indicators && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <TrendingUp className="h-4 w-4 text-primary" />
                            Success Indicators
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {viewingGoal.success_indicators.map((indicator, idx) => (
                              <div key={idx} className="flex items-start gap-2 p-3 border rounded-md">
                                <TrendingUp className="h-4 w-4 text-muted-foreground flex-shrink-0 mt-0.5" />
                                <span className="text-sm">{indicator}</span>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Risk Factors */}
                    {viewingGoal.risk_factors && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <AlertTriangle className="h-4 w-4 text-primary" />
                            Risk Factors
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {viewingGoal.risk_factors.map((risk, idx) => (
                              <div key={idx} className="flex items-start gap-2 p-3 border rounded-md border-l-4 border-muted-foreground">
                                <AlertTriangle className="h-4 w-4 text-muted-foreground flex-shrink-0 mt-0.5" />
                                <span className="text-sm">{risk}</span>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>

                  <TabsContent value="progress" className="space-y-4 mt-4">
                    {/* Progress Overview */}
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-base flex items-center gap-2">
                          <BarChart3 className="h-4 w-4 text-primary" />
                          Progress Overview
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-4">
                          <div className="text-center">
                            <div className="text-4xl font-bold text-primary mb-2">
                              {Math.round(viewingGoal.progress_score * 100)}%
                            </div>
                            <p className="text-sm text-muted-foreground">Overall Progress</p>
                          </div>
                          <Progress value={viewingGoal.progress_score * 100} className="h-4" />
                        </div>
                      </CardContent>
                    </Card>

                    {/* Progress Chart */}
                    <div className="space-y-2">
                      <h4 className="text-sm font-medium">Progress Trend</h4>
                      <div className="h-64 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={getProgressHistory(viewingGoal)}>
                            <defs>
                              <linearGradient id={`gradient-${viewingGoal.goal_id}`} x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                                <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                              </linearGradient>
                            </defs>
                            <XAxis dataKey="date" />
                            <YAxis />
                            <RechartsTooltip 
                              content={({ active, payload }) => {
                                if (active && payload && payload[0]) {
                                  return (
                                    <div className="bg-background border rounded p-2 shadow-sm">
                                      <p className="text-xs">{payload[0].payload.date}</p>
                                      <p className="text-xs font-medium">{payload[0].value}%</p>
                                    </div>
                                  )
                                }
                                return null
                              }}
                            />
                            <Area 
                              type="monotone" 
                              dataKey="value" 
                              stroke="hsl(var(--primary))" 
                              strokeWidth={2}
                              fill={`url(#gradient-${viewingGoal.goal_id})`}
                            />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </TabsContent>

                  <TabsContent value="insights" className="space-y-4 mt-4">
                    {/* AI Insights Placeholder */}
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-base flex items-center gap-2">
                          <Brain className="h-4 w-4 text-muted-foreground" />
                          AI Insights
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="text-center py-8">
                          <div className="w-12 h-12 border rounded-lg flex items-center justify-center mx-auto mb-4">
                            <Brain className="h-6 w-6 text-muted-foreground" />
                          </div>
                          <h3 className="text-lg font-semibold text-muted-foreground mb-2">AI Insights Coming Soon</h3>
                          <p className="text-muted-foreground text-sm">
                            Advanced AI insights and learning logs will be available as the goal progresses.
                          </p>
                        </div>
                      </CardContent>
                    </Card>

                    {/* Personality Traits */}
                    {viewingGoal.context?.personality_traits && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Activity className="h-4 w-4 text-primary" />
                            Personality Traits
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-3">
                            {Object.entries(viewingGoal.context.personality_traits).map(([trait, score]) => (
                              <div key={trait}>
                                <div className="flex items-center justify-between mb-1">
                                  <span className="text-sm font-medium capitalize">{trait}</span>
                                  <span className="text-sm text-muted-foreground">{score}/10</span>
                                </div>
                                <Progress value={(Number(score) / 10) * 100} className="h-2" />
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>

                  <TabsContent value="timeline" className="space-y-4 mt-4">
                    {/* Timeline */}
                    {viewingGoal.milestones && (
                      <Card>
                        <CardHeader className="pb-3">
                          <CardTitle className="text-base flex items-center gap-2">
                            <Calendar className="h-4 w-4 text-primary" />
                            Milestones Timeline
                          </CardTitle>
                          <p className="text-xs text-muted-foreground">
                            {formatDate(viewingGoal.started_at)} - {formatDate(viewingGoal.expires_at)}
                          </p>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-4">
                            {viewingGoal.milestones.map((milestone, idx) => {
                              const milestoneDate = new Date(new Date(viewingGoal.started_at).getTime() + milestone.day * 24 * 60 * 60 * 1000)
                              const isCompleted = milestone.day <= Math.floor((new Date().getTime() - new Date(viewingGoal.started_at).getTime()) / (24 * 60 * 60 * 1000))
                              const isUpcoming = milestoneDate > new Date()
                              
                              return (
                                <div key={idx} className={`p-4 border rounded-lg ${
                                  isCompleted ? 'bg-muted/20' :
                                  !isUpcoming ? 'bg-muted/10' :
                                  'bg-background'
                                }`}>
                                  <div className="flex items-start gap-3">
                                    <div className={`w-6 h-6 rounded-full flex items-center justify-center border-2 ${
                                      isCompleted ? 'bg-foreground border-foreground' :
                                      !isUpcoming ? 'bg-muted-foreground border-muted-foreground' :
                                      'bg-background border-muted-foreground'
                                    }`}>
                                      {isCompleted && <CheckCircle className="h-3 w-3 text-background" />}
                                      {!isUpcoming && !isCompleted && <Clock className="h-3 w-3 text-background" />}
                                      {isUpcoming && <span className="text-xs font-bold text-muted-foreground">{milestone.day}</span>}
                                    </div>
                                    <div className="flex-1">
                                      <div className="flex items-center justify-between mb-2">
                                        <h5 className="font-medium">Day {milestone.day} Milestone</h5>
                                        <Badge variant="outline">
                                          {isCompleted ? 'Completed' : isUpcoming ? 'Upcoming' : 'In Progress'}
                                        </Badge>
                                      </div>
                                      <p className="text-sm text-muted-foreground mb-2">{milestone.checkpoint}</p>
                                      <div className="text-xs text-muted-foreground">
                                        <span className="font-medium">Target:</span> {milestone.target}
                                      </div>
                                      <div className="text-xs text-muted-foreground">
                                        <span className="font-medium">Date:</span> {formatDate(milestoneDate.toISOString())}
                                      </div>
                                    </div>
                                  </div>
                                </div>
                              )
                            })}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>
                </Tabs>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowViewDialog(false)}>
                Close
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </TooltipProvider>
  )
}