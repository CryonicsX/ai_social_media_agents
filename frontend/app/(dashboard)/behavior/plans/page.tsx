"use client"

import { useState, useEffect } from "react"
import { Clock, Edit, MoreHorizontal, Pause, Play, Plus, Search, Trash2, Twitter, AlertCircle } from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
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
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "@/hooks/use-toast"

interface Character {
  character_id: string
  character_name: string
  character_description: {
    name: string
    age: number
    occupation: string
    education: string
    location: string
    interests: string[]
  }
  character_avatar: string
  behavior_count: number
  behaviors: Behavior[]
}

interface Behavior {
  behavior_id: string
  name: string
  platform: string
  status: string
  created_at: string
  last_executed: string | null
  execution_count: number
  plan?: {
    platform: string
    global_settings: {
      activity_level: string
      tone: string
      topic_focus: string[]
      include_hashtags: boolean
      max_posts_per_day: number
      max_length: number
      auto_research: boolean
      research_probability: number
      response_style: string
      emoji_usage: string
      formality_level: string
      voice_characteristics: string
      prompt_summary: string
      content_preferences: {
        include_links: boolean
        include_media: boolean
        mention_users: boolean
      }
      interaction_filters: {
        min_follower_count: number
        verified_only: boolean
        exclude_topics: string[]
      }
      custom_instructions: string
      suggested_emojis: string[]
    }
    actions: Array<{
      type: string
      interval_minutes: number
      parameters: any
    }>
  }
}

export default function BehaviorPlansPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid")
  const [filterCharacter, setFilterCharacter] = useState<string>("all")
  const [filterStatus, setFilterStatus] = useState<string>("all")
  const [characters, setCharacters] = useState<Character[]>([])
  const [allCharacters, setAllCharacters] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isCreating, setIsCreating] = useState(false)
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [createForm, setCreateForm] = useState({
    character_id: '',
    platform: 'twitter',
    behavior_prompt: ''
  })
  const [showEditDialog, setShowEditDialog] = useState(false)
  const [editingBehavior, setEditingBehavior] = useState<any>(null)
  const [editForm, setEditForm] = useState({
    behavior_prompt: ''
  })
  const [isEditing, setIsEditing] = useState(false)
  const [showViewDialog, setShowViewDialog] = useState(false)
  const [viewingBehavior, setViewingBehavior] = useState<any>(null)
  const [isLoadingView, setIsLoadingView] = useState(false)
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [deletingBehavior, setDeletingBehavior] = useState<any>(null)
  const [isDeleting, setIsDeleting] = useState(false)
  const { isAuthenticated } = useAuth()

  const fetchData = async () => {
    if (!isAuthenticated) {
      setIsLoading(false)
      return
    }

    try {
      setIsLoading(true)
      
      const [charactersWithBehaviorsResponse, allCharactersResponse] = await Promise.all([
        api.getCharactersWithBehaviors(),
        api.getCharacters()
      ])
      
      console.log('Characters with behaviors:', charactersWithBehaviorsResponse)
      console.log('All characters:', allCharactersResponse)
      
      if (charactersWithBehaviorsResponse.success) {
        setCharacters(charactersWithBehaviorsResponse.data.behaviors || [])
      } else {
        setError(charactersWithBehaviorsResponse.error || 'Failed to load behavior plans')
      }
      
      if (allCharactersResponse.success) {
        setAllCharacters(allCharactersResponse.data || [])
      }
      
    } catch (err) {
      console.error('Error fetching data:', err)
      setError(err instanceof Error ? err.message : 'An error occurred')
      toast({
        title: "Error",
        description: "Failed to load behavior plans",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [isAuthenticated])

  const handleCreateBehavior = async () => {
    if (!createForm.character_id || !createForm.behavior_prompt.trim()) {
      toast({
        title: "Error",
        description: "Please select a character and enter a behavior prompt",
        variant: "destructive",
      })
      return
    }

    try {
      setIsCreating(true)
      
      const response = await api.createBehavior(createForm.character_id, {
        platform: createForm.platform,
        behavior_prompt: createForm.behavior_prompt
      })
      
      console.log('Create behavior response:', response)
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Behavior plan created successfully!",
        })
        setShowCreateDialog(false)
        setCreateForm({ character_id: '', platform: 'twitter', behavior_prompt: '' })
        await fetchData() // Refresh the data
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to create behavior plan",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error creating behavior:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsCreating(false)
    }
  }

  const handleToggleBehavior = async (characterId: string, behaviorId: string, currentStatus: string) => {
    try {
      let response
      if (currentStatus === 'active') {
        response = await api.stopBehavior(characterId, behaviorId)
      } else {
        response = await api.startBehavior(characterId, behaviorId)
      }
      
      if (response.success) {
        toast({
          title: "Success",
          description: `Behavior ${currentStatus === 'active' ? 'stopped' : 'started'} successfully!`,
        })
        await fetchData() // Refresh the data
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to update behavior status",
          variant: "destructive",
        })
      }
    } catch (err) {
      console.error('Error toggling behavior:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    }
  }

  const handleDeleteBehavior = async () => {
    if (!deletingBehavior) return

    try {
      setIsDeleting(true)
      
      const response = await api.deleteBehavior(deletingBehavior.character.id, deletingBehavior.behavior_id)
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Behavior plan deleted successfully!",
        })
        setShowDeleteDialog(false)
        setDeletingBehavior(null)
        await fetchData() // Refresh the data
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to delete behavior plan",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error deleting behavior:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsDeleting(false)
    }
  }

  const handleViewBehavior = async (plan: any) => {
    try {
      setIsLoadingView(true)
      
      // Get detailed behavior plan
      const planResponse = await api.getBehaviorPlan(plan.character.id, plan.behavior_id)
      
      console.log('Behavior plan response:', planResponse)
      
      if (planResponse.success) {
        setViewingBehavior({ ...plan, planDetails: planResponse.data })
        setShowViewDialog(true)
      } else {
        toast({
          title: "Error",
          description: "Failed to load behavior plan",
          variant: "destructive",
        })
      }
    } catch (err) {
      console.error('Error loading behavior plan:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsLoadingView(false)
    }
  }

  const handleEditBehavior = async (plan: any) => {
    try {
      // Get detailed behavior information for editing
      const detailsResponse = await api.getBehaviorDetails(plan.character.id, plan.behavior_id)
      
      if (detailsResponse.success) {
        setEditingBehavior({ ...plan, details: detailsResponse.data })
        setEditForm({ behavior_prompt: '' })
        setShowEditDialog(true)
      } else {
        toast({
          title: "Error",
          description: "Failed to load behavior details",
          variant: "destructive",
        })
      }
    } catch (err) {
      console.error('Error loading behavior details:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    }
  }

  const handleSaveEdit = async () => {
    if (!editingBehavior || !editForm.behavior_prompt.trim()) {
      toast({
        title: "Error",
        description: "Please enter a behavior prompt",
        variant: "destructive",
      })
      return
    }

    try {
      setIsEditing(true)
      
      const response = await api.editBehavior(editingBehavior.character.id, editingBehavior.behavior_id, {
        behavior_prompt: editForm.behavior_prompt
      })
      
      if (response.success) {
        toast({
          title: "Success",
          description: "Behavior plan updated successfully!",
        })
        setShowEditDialog(false)
        setEditingBehavior(null)
        setEditForm({ behavior_prompt: '' })
        await fetchData() // Refresh the data
      } else {
        toast({
          title: "Error",
          description: response.error || "Failed to update behavior plan",
          variant: "destructive",
        })
      }
      
    } catch (err) {
      console.error('Error updating behavior:', err)
      toast({
        title: "Error",
        description: "An unexpected error occurred",
        variant: "destructive",
      })
    } finally {
      setIsEditing(false)
    }
  }

  const getCharacterInfo = (character: Character) => {
    const name = character.character_description?.name || character.character_name || 'Unknown Character'
    const avatar = character.character_avatar || `https://api.dicebear.com/7.x/personas/svg?seed=${encodeURIComponent(name)}`
    
    return { name, avatar }
  }

  const getActivityLevel = (behavior: Behavior) => {
    if (!behavior.plan?.global_settings) return 'medium'
    const maxPosts = behavior.plan.global_settings.max_posts_per_day || 0
    if (maxPosts >= 20) return 'high'
    if (maxPosts >= 10) return 'medium'
    return 'low'
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform.toLowerCase()) {
      case 'twitter':
        return <Twitter className="h-3 w-3" />
      default:
        return <Twitter className="h-3 w-3" />
    }
  }

  // Create a flat list of behaviors with character info
  const behaviorPlans = characters.flatMap(character => 
    (Array.isArray(character.behaviors) ? character.behaviors : []).map(behavior => ({
      ...behavior,
      character: {
        id: character.character_id,
        ...getCharacterInfo(character)
      },
      activityLevel: getActivityLevel(behavior)
    }))
  )

  // Filter behavior plans based on search query and filters
  const filteredPlans = behaviorPlans.filter(
    (plan) =>
      (plan.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        plan.character.name.toLowerCase().includes(searchQuery.toLowerCase())) &&
      (filterCharacter === "all" || plan.character.id === filterCharacter) &&
      (filterStatus === "all" || plan.status === filterStatus),
  )

  if (error) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Behavior", href: "/behavior" },
            { title: "Plans" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="flex flex-col items-center justify-center h-64">
            <AlertCircle className="h-8 w-8 text-destructive mb-4" />
            <h3 className="text-lg font-medium">Failed to load behavior plans</h3>
            <p className="text-sm text-muted-foreground mt-2">{error}</p>
            <Button onClick={fetchData} className="mt-4">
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
          { title: "Behavior", href: "/behavior" },
          { title: "Plans" }
        ]}
      >
        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogTrigger asChild>
            <Button size="sm" className="h-8 gap-1">
              <Plus className="h-4 w-4" />
              <span>New Plan</span>
            </Button>
          </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create Behavior Plan</DialogTitle>
                <DialogDescription>
                  Create a new automated behavior plan for one of your characters.
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="character">Character</Label>
                  <Select 
                    value={createForm.character_id} 
                    onValueChange={(value) => setCreateForm({...createForm, character_id: value})}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select a character" />
                    </SelectTrigger>
                    <SelectContent>
                      {allCharacters.map((character) => (
                        <SelectItem key={character.id} value={character.id}>
                          {character.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="platform">Platform</Label>
                  <Select 
                    value={createForm.platform} 
                    onValueChange={(value) => setCreateForm({...createForm, platform: value})}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="twitter">Twitter</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="behavior_prompt">Behavior Prompt</Label>
                  <Textarea
                    id="behavior_prompt"
                    placeholder="Describe how you want this character to behave on the platform..."
                    value={createForm.behavior_prompt}
                    onChange={(e) => setCreateForm({...createForm, behavior_prompt: e.target.value})}
                    rows={4}
                  />
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                  Cancel
                </Button>
                <Button onClick={handleCreateBehavior} disabled={isCreating}>
                  {isCreating ? "Creating..." : "Create Behavior"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">

          <div className="flex flex-col gap-4 md:flex-row md:items-center">
            <div className="relative flex-1 md:max-w-sm">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search plans..."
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
                  {characters.map((character) => {
                    const charInfo = getCharacterInfo(character)
                    return (
                      <SelectItem key={character.character_id} value={character.character_id}>
                        {charInfo.name}
                      </SelectItem>
                    )
                  })}
                </SelectContent>
              </Select>
              <Select value={filterStatus} onValueChange={setFilterStatus}>
                <SelectTrigger className="w-[150px]">
                  <SelectValue placeholder="All Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                </SelectContent>
              </Select>
              <Tabs defaultValue="grid" onValueChange={(value) => setViewMode(value as "grid" | "list")}>
                <TabsList className="grid w-16 grid-cols-2">
                  <TabsTrigger value="grid" className="px-3">
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      className="h-4 w-4"
                    >
                      <rect width="7" height="7" x="3" y="3" rx="1" />
                      <rect width="7" height="7" x="14" y="3" rx="1" />
                      <rect width="7" height="7" x="14" y="14" rx="1" />
                      <rect width="7" height="7" x="3" y="14" rx="1" />
                    </svg>
                  </TabsTrigger>
                  <TabsTrigger value="list" className="px-3">
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      className="h-4 w-4"
                    >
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

          <div className="mt-6">
            {isLoading ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Card key={i} className="overflow-hidden">
                    <CardHeader className="p-4">
                      <div className="flex items-start justify-between">
                        <div className="space-y-2">
                          <Skeleton className="h-4 w-32" />
                          <div className="flex items-center gap-2">
                            <Skeleton className="h-5 w-5 rounded-full" />
                            <Skeleton className="h-3 w-24" />
                          </div>
                        </div>
                        <Skeleton className="h-8 w-8" />
                      </div>
                    </CardHeader>
                    <CardContent className="p-4 pt-0">
                      <div className="flex gap-2">
                        <Skeleton className="h-5 w-16" />
                        <Skeleton className="h-5 w-20" />
                        <Skeleton className="h-5 w-24" />
                      </div>
                      <Separator className="my-3" />
                      <div className="space-y-2">
                        {Array.from({ length: 3 }).map((_, j) => (
                          <div key={j} className="flex justify-between">
                            <Skeleton className="h-3 w-20" />
                            <Skeleton className="h-3 w-16" />
                          </div>
                        ))}
                      </div>
                    </CardContent>
                    <CardFooter className="flex justify-between border-t p-4">
                      <Skeleton className="h-8 w-20" />
                      <Skeleton className="h-8 w-24" />
                    </CardFooter>
                  </Card>
                ))}
              </div>
            ) : viewMode === "grid" ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {filteredPlans.map((plan) => (
                  <Card key={plan.behavior_id} className="overflow-hidden">
                    <CardHeader className="p-4">
                      <div className="flex items-start justify-between">
                        <div>
                          <CardTitle className="text-base">{plan.name}</CardTitle>
                          <CardDescription className="flex items-center gap-2">
                            <Avatar className="h-5 w-5">
                              <AvatarImage
                                src={plan.character.avatar}
                                alt={plan.character.name}
                              />
                              <AvatarFallback>{plan.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                            </Avatar>
                            <span>{plan.character.name}</span>
                          </CardDescription>
                        </div>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon" className="h-8 w-8">
                              <MoreHorizontal className="h-4 w-4" />
                              <span className="sr-only">More options</span>
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => handleEditBehavior(plan)}>
                              <Edit className="mr-2 h-4 w-4" />
                              <span>Edit Plan</span>
                            </DropdownMenuItem>
                            <DropdownMenuItem>
                              <Clock className="mr-2 h-4 w-4" />
                              <span>View Activity</span>
                            </DropdownMenuItem>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem 
                              className="text-destructive" 
                              onClick={() => {
                                setDeletingBehavior(plan)
                                setShowDeleteDialog(true)
                              }}
                            >
                              <Trash2 className="mr-2 h-4 w-4" />
                              <span>Delete Plan</span>
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </CardHeader>
                    <CardContent className="p-4 pt-0">
                      <div className="flex flex-wrap gap-2">
                        <Badge variant={plan.status === "active" ? "default" : "outline"}>
                          {plan.status === "active" ? "Active" : "Inactive"}
                        </Badge>
                        <Badge variant="outline" className="flex items-center gap-1">
                          {getPlatformIcon(plan.platform)}
                          <span>{plan.platform.charAt(0).toUpperCase() + plan.platform.slice(1)}</span>
                        </Badge>
                        <Badge variant="secondary">{plan.activityLevel} activity</Badge>
                      </div>
                      <Separator className="my-3" />
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">Created:</span>
                          <span>{new Date(plan.created_at).toLocaleDateString()}</span>
                        </div>
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">Executions:</span>
                          <span>{plan.execution_count}</span>
                        </div>
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">Max Posts/Day:</span>
                          <span>{plan.plan?.global_settings?.max_posts_per_day || 0}</span>
                        </div>
                      </div>
                    </CardContent>
                    <CardFooter className="flex justify-between border-t p-4">
                      <Button
                        variant="outline"
                        size="sm"
                        className={plan.status === "active" ? "text-amber-500" : "text-green-500"}
                        onClick={() => handleToggleBehavior(plan.character.id, plan.behavior_id, plan.status)}
                      >
                        {plan.status === "active" ? (
                          <>
                            <Pause className="mr-2 h-4 w-4" />
                            Stop
                          </>
                        ) : (
                          <>
                            <Play className="mr-2 h-4 w-4" />
                            Start
                          </>
                        )}
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => handleViewBehavior(plan)}>
                        <Edit className="mr-2 h-4 w-4" />
                        View Plan
                      </Button>
                    </CardFooter>
                  </Card>
                ))}
              </div>
            ) : (
              <div className="rounded-lg border">
                <div className="flex flex-col">
                  {filteredPlans.map((plan) => (
                    <div key={plan.behavior_id} className="flex items-center justify-between border-b p-4 last:border-0">
                      <div className="flex items-center gap-4">
                        <Avatar className="h-10 w-10">
                          <AvatarImage src={plan.character.avatar} alt={plan.character.name} />
                          <AvatarFallback>{plan.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                        </Avatar>
                        <div>
                          <div className="font-medium">{plan.name}</div>
                          <div className="text-sm text-muted-foreground">{plan.character.name}</div>
                        </div>
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="hidden md:flex items-center gap-2">
                          <Badge variant={plan.status === "active" ? "default" : "outline"}>
                            {plan.status === "active" ? "Active" : "Inactive"}
                          </Badge>
                          <Badge variant="outline" className="flex items-center gap-1">
                            {getPlatformIcon(plan.platform)}
                            <span>{plan.platform.charAt(0).toUpperCase() + plan.platform.slice(1)}</span>
                          </Badge>
                          <Badge variant="secondary">{plan.activityLevel} activity</Badge>
                        </div>
                        <div className="hidden md:block text-sm text-muted-foreground">
                          Created {new Date(plan.created_at).toLocaleDateString()}
                        </div>
                        <div className="flex items-center gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            className={`h-8 ${plan.status === "active" ? "text-amber-500" : "text-green-500"}`}
                            onClick={() => handleToggleBehavior(plan.character.id, plan.behavior_id, plan.status)}
                          >
                            {plan.status === "active" ? (
                              <>
                                <Pause className="mr-2 h-4 w-4" />
                                Stop
                              </>
                            ) : (
                              <>
                                <Play className="mr-2 h-4 w-4" />
                                Start
                              </>
                            )}
                          </Button>
                          <Button variant="outline" size="sm" className="h-8" onClick={() => handleViewBehavior(plan)}>
                            <Edit className="mr-2 h-4 w-4" />
                            View Plan
                          </Button>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon" className="h-8 w-8">
                                <MoreHorizontal className="h-4 w-4" />
                                <span className="sr-only">More options</span>
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem>
                                <Clock className="mr-2 h-4 w-4" />
                                <span>View Activity</span>
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem 
                                className="text-destructive" 
                                onClick={() => {
                                  setDeletingBehavior(plan)
                                  setShowDeleteDialog(true)
                                }}
                              >
                                <Trash2 className="mr-2 h-4 w-4" />
                                <span>Delete Plan</span>
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {filteredPlans.length === 0 && !isLoading && (
              <div className="mt-10 flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
                <Clock className="h-10 w-10 text-muted-foreground" />
                <h3 className="mt-4 text-lg font-medium">No behavior plans found</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  {searchQuery || filterCharacter !== "all" || filterStatus !== "all"
                    ? "Try a different search term or filter"
                    : "Get started by creating a new behavior plan"}
                </p>
                <Button onClick={() => setShowCreateDialog(true)} className="mt-6">
                  <Plus className="mr-2 h-4 w-4" />
                  Create Behavior Plan
                </Button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Behavior Plan</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this behavior plan? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          {deletingBehavior && (
            <div className="py-4">
              <div className="flex items-center gap-3">
                <Avatar className="h-10 w-10">
                  <AvatarImage src={deletingBehavior.character.avatar} alt={deletingBehavior.character.name} />
                  <AvatarFallback>{deletingBehavior.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div>
                  <div className="font-medium">{deletingBehavior.name}</div>
                  <div className="text-sm text-muted-foreground">{deletingBehavior.character.name}</div>
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDeleteDialog(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteBehavior} disabled={isDeleting}>
              {isDeleting ? "Deleting..." : "Delete"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* View Behavior Plan Dialog */}
      <Dialog open={showViewDialog} onOpenChange={setShowViewDialog}>
        <DialogContent className="max-w-4xl max-h-[85vh] overflow-y-auto">
          <DialogHeader className="space-y-3">
            <DialogTitle className="text-xl font-semibold">Behavior Plan Details</DialogTitle>
            <DialogDescription className="text-sm">
              View configuration and automated actions for this behavior plan.
            </DialogDescription>
          </DialogHeader>
          {viewingBehavior && (
            <div className="space-y-4">
              {/* Character Info */}
              <div className="flex items-center gap-3 p-3 bg-muted/30 rounded-lg border">
                <Avatar className="h-10 w-10">
                  <AvatarImage src={viewingBehavior.character.avatar} alt={viewingBehavior.character.name} />
                  <AvatarFallback>{viewingBehavior.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div className="flex-1">
                  <div className="font-medium">{viewingBehavior.character.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {viewingBehavior.platform.charAt(0).toUpperCase() + viewingBehavior.platform.slice(1)} Behavior
                  </div>
                </div>
                <div className="flex gap-1">
                  <Badge variant={viewingBehavior.status === "active" ? "default" : "outline"} className="text-xs">
                    {viewingBehavior.status === "active" ? "Active" : "Inactive"}
                  </Badge>
                  <Badge variant="secondary" className="text-xs">{viewingBehavior.activityLevel}</Badge>
                </div>
              </div>

              {/* Behavior Plan Details */}
              {viewingBehavior.planDetails?.plan && (
                <div className="space-y-4">
                  {/* Global Settings */}
                  {viewingBehavior.planDetails.plan.global_settings && (
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-base">Global Settings</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Activity Level</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.activity_level}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Tone</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.tone}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Max Posts/Day</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.max_posts_per_day}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Max Length</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.max_length}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Response Style</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.response_style}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Emoji Usage</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.emoji_usage}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Formality Level</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.formality_level}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Include Hashtags</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.include_hashtags ? '✓' : '✗'}</div>
                          </div>
                          <div className="p-2 bg-muted/30 rounded text-center">
                            <div className="text-xs text-muted-foreground">Auto Research</div>
                            <div className="text-sm font-medium">{viewingBehavior.planDetails.plan.global_settings.auto_research ? '✓' : '✗'}</div>
                          </div>
                        </div>
                        
                        {viewingBehavior.planDetails.plan.global_settings.topic_focus && Array.isArray(viewingBehavior.planDetails.plan.global_settings.topic_focus) && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Topic Focus</div>
                            <div className="flex flex-wrap gap-1">
                              {viewingBehavior.planDetails.plan.global_settings.topic_focus.map((topic: string, index: number) => (
                                <Badge key={index} variant="secondary" className="text-xs">
                                  {topic}
                                </Badge>
                              ))}
                            </div>
                          </div>
                        )}
                        
                        {viewingBehavior.planDetails.plan.global_settings.suggested_emojis && Array.isArray(viewingBehavior.planDetails.plan.global_settings.suggested_emojis) && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Suggested Emojis</div>
                            <div className="flex flex-wrap gap-1">
                              {viewingBehavior.planDetails.plan.global_settings.suggested_emojis.map((emoji: string, index: number) => (
                                <span key={index} className="text-sm p-1 bg-muted/30 rounded">
                                  {emoji}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                        
                        {viewingBehavior.planDetails.plan.global_settings.prompt_summary && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Prompt Summary</div>
                            <p className="text-xs p-2 bg-muted/30 rounded border text-muted-foreground">
                              {viewingBehavior.planDetails.plan.global_settings.prompt_summary}
                            </p>
                          </div>
                        )}
                        
                        {viewingBehavior.planDetails.plan.global_settings.custom_instructions && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Custom Instructions</div>
                            <p className="text-xs p-2 bg-muted/30 rounded border text-muted-foreground whitespace-pre-wrap">
                              {viewingBehavior.planDetails.plan.global_settings.custom_instructions}
                            </p>
                          </div>
                        )}
                        
                        {/* Content Preferences */}
                        {viewingBehavior.planDetails.plan.global_settings.content_preferences && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Content Preferences</div>
                            <div className="grid grid-cols-3 gap-2">
                              <div className="p-2 bg-muted/30 rounded text-xs text-center">
                                <div className="font-medium">Include Links</div>
                                <div>{viewingBehavior.planDetails.plan.global_settings.content_preferences.include_links ? '✓' : '✗'}</div>
                              </div>
                              <div className="p-2 bg-muted/30 rounded text-xs text-center">
                                <div className="font-medium">Include Media</div>
                                <div>{viewingBehavior.planDetails.plan.global_settings.content_preferences.include_media ? '✓' : '✗'}</div>
                              </div>
                              <div className="p-2 bg-muted/30 rounded text-xs text-center">
                                <div className="font-medium">Mention Users</div>
                                <div>{viewingBehavior.planDetails.plan.global_settings.content_preferences.mention_users ? '✓' : '✗'}</div>
                              </div>
                            </div>
                          </div>
                        )}
                        
                        {/* Interaction Filters */}
                        {viewingBehavior.planDetails.plan.global_settings.interaction_filters && (
                          <div>
                            <div className="text-xs font-medium text-muted-foreground mb-2">Interaction Filters</div>
                            <div className="grid grid-cols-2 gap-2">
                              <div className="p-2 bg-muted/30 rounded text-xs text-center">
                                <div className="font-medium">Min Followers</div>
                                <div>{viewingBehavior.planDetails.plan.global_settings.interaction_filters.min_follower_count}</div>
                              </div>
                              <div className="p-2 bg-muted/30 rounded text-xs text-center">
                                <div className="font-medium">Verified Only</div>
                                <div>{viewingBehavior.planDetails.plan.global_settings.interaction_filters.verified_only ? '✓' : '✗'}</div>
                              </div>
                            </div>
                            {viewingBehavior.planDetails.plan.global_settings.interaction_filters.exclude_topics && Array.isArray(viewingBehavior.planDetails.plan.global_settings.interaction_filters.exclude_topics) && (
                              <div className="mt-2">
                                <div className="text-xs font-medium text-muted-foreground mb-1">Exclude Topics</div>
                                <div className="flex flex-wrap gap-1">
                                  {viewingBehavior.planDetails.plan.global_settings.interaction_filters.exclude_topics.map((topic: string, index: number) => (
                                    <Badge key={index} variant="destructive" className="text-xs">
                                      {topic}
                                    </Badge>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        )}
                      </CardContent>
                    </Card>
                  )}

                  {/* Automated Actions */}
                  {viewingBehavior.planDetails.plan.actions && Array.isArray(viewingBehavior.planDetails.plan.actions) && (
                    <Card>
                      <CardHeader className="pb-3">
                        <CardTitle className="text-base">Automated Actions ({viewingBehavior.planDetails.plan.actions.length})</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          {viewingBehavior.planDetails.plan.actions.map((action: any, index: number) => (
                            <div key={index} className="border border-l-4 border-l-primary rounded-lg p-3">
                              <div className="flex items-center justify-between mb-2">
                                <div className="text-sm font-medium capitalize">{action.type.replace('_', ' ')}</div>
                                <Badge variant="outline" className="text-xs">Every {action.interval_minutes}m</Badge>
                              </div>
                              {action.parameters && (
                                <div className="space-y-2 text-xs">
                                  {/* Strategy */}
                                  {(action.parameters.content_strategy || action.parameters.reply_strategy) && (
                                    <div>
                                      <span className="text-sm font-medium">Strategy</span>
                                      <p className="text-sm mt-1 p-2 bg-muted/50 rounded">
                                        {action.parameters.content_strategy || action.parameters.reply_strategy}
                                      </p>
                                    </div>
                                  )}
                                  
                                  {/* Interaction Settings */}
                                  {action.parameters.interaction_settings && (
                                    <div>
                                      <span className="text-sm font-medium">Interaction Ratios</span>
                                      <div className="grid grid-cols-3 gap-2 mt-2">
                                        <div className="p-2 bg-muted/50 rounded text-sm text-center">
                                          <div className="font-medium">Likes</div>
                                          <div className="text-lg">{(action.parameters.interaction_settings.like_ratio * 100).toFixed(0)}%</div>
                                        </div>
                                        <div className="p-2 bg-muted/50 rounded text-sm text-center">
                                          <div className="font-medium">Replies</div>
                                          <div className="text-lg">{(action.parameters.interaction_settings.reply_ratio * 100).toFixed(0)}%</div>
                                        </div>
                                        <div className="p-2 bg-muted/50 rounded text-sm text-center">
                                          <div className="font-medium">Retweets</div>
                                          <div className="text-lg">{(action.parameters.interaction_settings.retweet_ratio * 100).toFixed(0)}%</div>
                                        </div>
                                      </div>
                                    </div>
                                  )}
                                  
                                  {/* Action Specific Parameters */}
                                  <div className="grid grid-cols-2 gap-3">
                                    {action.parameters.max_tweets_to_process && (
                                      <div className="p-2 bg-muted/50 rounded text-sm">
                                        <div className="font-medium">Max Tweets to Process</div>
                                        <div>{action.parameters.max_tweets_to_process}</div>
                                      </div>
                                    )}
                                    {action.parameters.count && (
                                      <div className="p-2 bg-muted/50 rounded text-sm">
                                        <div className="font-medium">Search Count</div>
                                        <div>{action.parameters.count}</div>
                                      </div>
                                    )}
                                    {action.parameters.response_style && (
                                      <div className="p-2 bg-muted/50 rounded text-sm">
                                        <div className="font-medium">Response Style</div>
                                        <div>{action.parameters.response_style}</div>
                                      </div>
                                    )}
                                    {action.parameters.tone && (
                                      <div className="p-2 bg-muted/50 rounded text-sm">
                                        <div className="font-medium">Tone</div>
                                        <div>{action.parameters.tone}</div>
                                      </div>
                                    )}
                                  </div>
                                  
                                  {/* Search Focus (for search actions) */}
                                  {action.parameters.search_focus && Array.isArray(action.parameters.search_focus) && (
                                    <div>
                                      <span className="text-sm font-medium">Search Focus</span>
                                      <div className="flex flex-wrap gap-1 mt-1">
                                        {action.parameters.search_focus.map((focus: string, focusIndex: number) => (
                                          <Badge key={focusIndex} variant="secondary" className="text-xs">
                                            {focus}
                                          </Badge>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                  
                                  {/* Topic Focus */}
                                  {action.parameters.topic_focus && Array.isArray(action.parameters.topic_focus) && (
                                    <div>
                                      <span className="text-sm font-medium">Topic Focus</span>
                                      <div className="flex flex-wrap gap-1 mt-1">
                                        {action.parameters.topic_focus.map((topic: string, topicIndex: number) => (
                                          <Badge key={topicIndex} variant="outline" className="text-xs">
                                            {topic}
                                          </Badge>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  )}
                </div>
              )}
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowViewDialog(false)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Behavior Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Edit Behavior Plan</DialogTitle>
            <DialogDescription>
              View and edit the behavior plan details. Enter your modifications in the prompt field below.
            </DialogDescription>
          </DialogHeader>
          {editingBehavior && (
            <div className="space-y-6">
              {/* Character Info */}
              <div className="flex items-center gap-3 p-4 bg-muted/50 rounded-lg">
                <Avatar className="h-12 w-12">
                  <AvatarImage src={editingBehavior.character.avatar} alt={editingBehavior.character.name} />
                  <AvatarFallback>{editingBehavior.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div>
                  <div className="font-medium text-lg">{editingBehavior.character.name}</div>
                  <div className="text-sm text-muted-foreground">
                    {editingBehavior.platform.charAt(0).toUpperCase() + editingBehavior.platform.slice(1)} Behavior Plan
                  </div>
                </div>
                <div className="ml-auto flex gap-2">
                  <Badge variant={editingBehavior.status === "active" ? "default" : "outline"}>
                    {editingBehavior.status === "active" ? "Active" : "Inactive"}
                  </Badge>
                  <Badge variant="secondary">{editingBehavior.activityLevel} activity</Badge>
                </div>
              </div>

              {/* Behavior Plan Details */}
              {editingBehavior.plan && (
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Current Plan Configuration</h3>
                  
                  {/* Global Settings */}
                  {editingBehavior.plan.global_settings && (
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-base">Global Settings</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <span className="text-sm font-medium">Activity Level:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.activity_level}</span>
                          </div>
                          <div>
                            <span className="text-sm font-medium">Tone:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.tone}</span>
                          </div>
                          <div>
                            <span className="text-sm font-medium">Max Posts/Day:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.max_posts_per_day}</span>
                          </div>
                          <div>
                            <span className="text-sm font-medium">Max Length:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.max_length}</span>
                          </div>
                          <div>
                            <span className="text-sm font-medium">Response Style:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.response_style}</span>
                          </div>
                          <div>
                            <span className="text-sm font-medium">Formality:</span>
                            <span className="ml-2 text-sm">{editingBehavior.plan.global_settings.formality_level}</span>
                          </div>
                        </div>
                        
                        {editingBehavior.plan.global_settings.topic_focus && Array.isArray(editingBehavior.plan.global_settings.topic_focus) && (
                          <div>
                            <span className="text-sm font-medium">Topic Focus:</span>
                            <div className="flex flex-wrap gap-1 mt-1">
                              {editingBehavior.plan.global_settings.topic_focus.map((topic: string, index: number) => (
                                <Badge key={index} variant="outline" className="text-xs">
                                  {topic}
                                </Badge>
                              ))}
                            </div>
                          </div>
                        )}
                        
                        {editingBehavior.plan.global_settings.prompt_summary && (
                          <div>
                            <span className="text-sm font-medium">Prompt Summary:</span>
                            <p className="text-sm mt-1 p-2 bg-muted rounded text-muted-foreground">
                              {editingBehavior.plan.global_settings.prompt_summary}
                            </p>
                          </div>
                        )}
                        
                        {editingBehavior.plan.global_settings.custom_instructions && (
                          <div>
                            <span className="text-sm font-medium">Custom Instructions:</span>
                            <p className="text-sm mt-1 p-2 bg-muted rounded text-muted-foreground whitespace-pre-wrap">
                              {editingBehavior.plan.global_settings.custom_instructions}
                            </p>
                          </div>
                        )}
                      </CardContent>
                    </Card>
                  )}

                  {/* Actions */}
                  {editingBehavior.plan.actions && Array.isArray(editingBehavior.plan.actions) && (
                    <Card>
                      <CardHeader>
                        <CardTitle className="text-base">Automated Actions ({editingBehavior.plan.actions.length})</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          {editingBehavior.plan.actions.map((action: any, index: number) => (
                            <div key={index} className="border rounded-lg p-3">
                              <div className="flex items-center justify-between mb-2">
                                <Badge variant="outline">{action.type}</Badge>
                                <span className="text-sm text-muted-foreground">
                                  Every {action.interval_minutes} minutes
                                </span>
                              </div>
                              {action.parameters && (
                                <div className="text-sm space-y-1">
                                  {action.parameters.content_strategy && (
                                    <div>
                                      <span className="font-medium">Strategy:</span>
                                      <span className="ml-2">{action.parameters.content_strategy}</span>
                                    </div>
                                  )}
                                  {action.parameters.reply_strategy && (
                                    <div>
                                      <span className="font-medium">Reply Strategy:</span>
                                      <span className="ml-2">{action.parameters.reply_strategy}</span>
                                    </div>
                                  )}
                                  {action.parameters.interaction_settings && (
                                    <div className="flex gap-4 mt-2">
                                      <span className="text-xs">
                                        Likes: {(action.parameters.interaction_settings.like_ratio * 100).toFixed(0)}%
                                      </span>
                                      <span className="text-xs">
                                        Replies: {(action.parameters.interaction_settings.reply_ratio * 100).toFixed(0)}%
                                      </span>
                                      <span className="text-xs">
                                        Retweets: {(action.parameters.interaction_settings.retweet_ratio * 100).toFixed(0)}%
                                      </span>
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  )}
                </div>
              )}

              {/* Edit Form */}
              <div className="space-y-4">
                <h3 className="text-lg font-semibold">Modify Behavior Plan</h3>
                <div>
                  <Label htmlFor="edit_behavior_prompt">Behavior Modification Prompt</Label>
                  <Textarea
                    id="edit_behavior_prompt"
                    placeholder="Describe the modifications you want to make to this behavior plan..."
                    value={editForm.behavior_prompt}
                    onChange={(e) => setEditForm({...editForm, behavior_prompt: e.target.value})}
                    rows={4}
                    className="mt-1"
                  />
                  <p className="text-xs text-muted-foreground mt-1">
                    Describe the changes you want to make to this behavior plan. For example: "increase retweet rate to 0.8" or "change tone to more aggressive".
                  </p>
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowEditDialog(false)}>
              Cancel
            </Button>
            <Button onClick={handleSaveEdit} disabled={isEditing}>
              {isEditing ? "Updating..." : "Update Behavior"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}