"use client"

import { useState, useEffect } from "react"
import {
  Check,
  ExternalLink,
  Instagram,
  MoreHorizontal,
  Plus,
  RefreshCw,
  Settings,
  Trash2,
  Twitter,
} from "lucide-react"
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
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Skeleton } from "@/components/ui/skeleton"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "sonner"

interface ConnectedCharacter {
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
  character_personality: Record<string, number>
  created_at: string
  connected_platforms: Array<{
    platform: string
    username: string
    display_name: string
    profile_image_url: string
    followers_count: number
    following_count: number
    verified: boolean
    connected_at: string
    connection_status: string
    auth_error: boolean
    last_error: string | null
    cookies: any[]
    has_cookies: boolean
    cookies_count: number
    metrics: {
      tweet_count: number
      bio: string
      location: string
      language: string
      proxy: string | null
      captcha_solver: string | null
    }
  }>
  total_connections: number
  active_connections: number
  error_connections: number
}

interface AvailablePlatform {
  name: string
  display_name: string
  status: string
  supported_actions: string[]
  required_credentials: Array<{
    name: string
    type: string
    description: string
    required: boolean
    default?: string
  }>
  description: string
}

export default function SocialPlatformsPage() {
  const { isAuthenticated } = useAuth()
  const [activeTab, setActiveTab] = useState("connected")
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  
  // Data states
  const [connectedCharacters, setConnectedCharacters] = useState<ConnectedCharacter[]>([])
  const [availablePlatforms, setAvailablePlatforms] = useState<AvailablePlatform[]>([])
  
  // Modal states
  const [isConnecting, setIsConnecting] = useState(false)
  const [selectedPlatform, setSelectedPlatform] = useState<string | null>(null)
  const [selectedCharacter, setSelectedCharacter] = useState<ConnectedCharacter | null>(null)
  const [selectedCharacterId, setSelectedCharacterId] = useState<string | null>(null)
  const [showSettings, setShowSettings] = useState(false)
  const [isRefreshing, setIsRefreshing] = useState<string | null>(null)
  const [allCharacters, setAllCharacters] = useState<any[]>([])
  
  // Settings form states
  const [platformCredentials, setPlatformCredentials] = useState({
    cookies: "",
    language: "en",
    proxy: "",
    captcha_solver: ""
  })

  useEffect(() => {
    const fetchData = async () => {
      if (!isAuthenticated) {
        setIsLoading(false)
        return
      }

      try {
        const [connectedResponse, availableResponse, charactersResponse] = await Promise.all([
          api.getConnectedPlatforms(),
          api.getPlatforms(),
          api.getCharacters()
        ])

        if (connectedResponse.success) {
          setConnectedCharacters(connectedResponse.data || [])
        } else {
          setError(connectedResponse.error || 'Failed to fetch connected platforms')
        }

        if (availableResponse.success) {
          setAvailablePlatforms(availableResponse.data || [])
        }

        if (charactersResponse.success) {
          setAllCharacters(charactersResponse.data || [])
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred')
      } finally {
        setIsLoading(false)
      }
    }

    fetchData()
  }, [isAuthenticated])

  const handleRefresh = async (characterId: string, platform: string) => {
    setIsRefreshing(`${characterId}-${platform}`)
    try {
      const response = await api.refreshPlatformConnection(characterId, platform)
      if (response.success) {
        toast.success(`${platform} connection refreshed successfully!`)
        // Refresh the data
        const connectedResponse = await api.getConnectedPlatforms()
        if (connectedResponse.success) {
          setConnectedCharacters(connectedResponse.data || [])
        }
      } else {
        toast.error(response.error || "Failed to refresh connection")
      }
    } catch (error) {
      console.error('Error refreshing connection:', error)
      toast.error("An unexpected error occurred")
    } finally {
      setIsRefreshing(null)
    }
  }

  const handleUpdateSettings = async (characterId: string, platform: string) => {
    if (!platformCredentials.cookies.trim()) {
      toast.error("Cookies are required")
      return
    }

    try {
      // Parse cookies JSON
      let cookiesArray = []
      try {
        cookiesArray = JSON.parse(platformCredentials.cookies)
        if (!Array.isArray(cookiesArray)) {
          throw new Error("Cookies must be an array")
        }
      } catch (e) {
        toast.error("Invalid cookies format. Please provide a valid JSON array.")
        return
      }

      const credentials = {
        cookies: cookiesArray,
        language: platformCredentials.language || "en",
        ...(platformCredentials.proxy && { proxy: platformCredentials.proxy }),
        ...(platformCredentials.captcha_solver && { captcha_solver: platformCredentials.captcha_solver })
      }

      const response = await api.connectCharacterToPlatform(characterId, platform, credentials)
      
      if (response.success) {
        toast.success(`${platform} settings updated successfully!`)
        setShowSettings(false)
        setPlatformCredentials({
          cookies: "",
          language: "en",
          proxy: "",
          captcha_solver: ""
        })
        // Refresh data
        const connectedResponse = await api.getConnectedPlatforms()
        if (connectedResponse.success) {
          setConnectedCharacters(connectedResponse.data || [])
        }
      } else {
        toast.error(response.error || "Failed to update settings")
      }
    } catch (error) {
      console.error('Error updating settings:', error)
      toast.error("An unexpected error occurred")
    }
  }

  const openSettings = (character: ConnectedCharacter, platformData: any) => {
    setSelectedCharacter(character)
    setSelectedPlatform(platformData.platform)
    setPlatformCredentials({
      cookies: JSON.stringify(platformData.cookies || [], null, 2),
      language: platformData.metrics?.language || "en",
      proxy: platformData.metrics?.proxy || "",
      captcha_solver: platformData.metrics?.captcha_solver || ""
    })
    setShowSettings(true)
  }

  const openConnectModal = (platformName: string) => {
    setSelectedPlatform(platformName)
    setSelectedCharacterId(null)
    setPlatformCredentials({
      cookies: "",
      language: "en",
      proxy: "",
      captcha_solver: ""
    })
    setIsConnecting(true)
  }

  const handleConnectPlatform = async () => {
    if (!selectedCharacterId || !selectedPlatform) {
      toast.error("Please select a character")
      return
    }

    if (!platformCredentials.cookies.trim()) {
      toast.error("Cookies are required")
      return
    }

    try {
      // Parse cookies JSON
      let cookiesArray = []
      try {
        cookiesArray = JSON.parse(platformCredentials.cookies)
        if (!Array.isArray(cookiesArray)) {
          throw new Error("Cookies must be an array")
        }
      } catch (e) {
        toast.error("Invalid cookies format. Please provide a valid JSON array.")
        return
      }

      const credentials = {
        cookies: cookiesArray,
        language: platformCredentials.language || "en",
        ...(platformCredentials.proxy && { proxy: platformCredentials.proxy }),
        ...(platformCredentials.captcha_solver && { captcha_solver: platformCredentials.captcha_solver })
      }

      const response = await api.connectCharacterToPlatform(selectedCharacterId, selectedPlatform, credentials)
      
      if (response.success) {
        toast.success(`Successfully connected to ${selectedPlatform}!`)
        setIsConnecting(false)
        setPlatformCredentials({
          cookies: "",
          language: "en",
          proxy: "",
          captcha_solver: ""
        })
        // Refresh data
        const connectedResponse = await api.getConnectedPlatforms()
        if (connectedResponse.success) {
          setConnectedCharacters(connectedResponse.data || [])
        }
      } else {
        toast.error(response.error || "Failed to connect to platform")
      }
    } catch (error) {
      console.error('Error connecting to platform:', error)
      toast.error("An unexpected error occurred")
    }
  }

  const handleDisconnect = async (characterId: string, platform: string) => {
    try {
      const response = await api.disconnectCharacterFromPlatform(characterId, platform)
      
      if (response.success) {
        toast.success(`Successfully disconnected from ${platform}!`)
        // Refresh data
        const connectedResponse = await api.getConnectedPlatforms()
        if (connectedResponse.success) {
          setConnectedCharacters(connectedResponse.data || [])
        }
      } else {
        toast.error(response.error || "Failed to disconnect from platform")
      }
    } catch (error) {
      console.error('Error disconnecting from platform:', error)
      toast.error("An unexpected error occurred")
    }
  }

  const handleViewProfile = (platform: any) => {
    let profileUrl = ""
    
    switch (platform.platform.toLowerCase()) {
      case 'twitter':
        profileUrl = `https://x.com/${platform.username}`
        break
      case 'instagram':
        profileUrl = `https://instagram.com/${platform.username}`
        break
      case 'facebook':
        profileUrl = `https://facebook.com/${platform.username}`
        break
      default:
        toast.error("Profile URL not supported for this platform")
        return
    }

    window.open(profileUrl, '_blank')
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Social Media", href: "/social" },
          { title: "Platforms" }
        ]}
      >
        <Button asChild size="sm" className="h-8 gap-1">
          <Link href="/characters/create">
            <Plus className="h-4 w-4" />
            <span>Create Character</span>
          </Link>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">

          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList>
              <TabsTrigger value="connected">Connected Platforms</TabsTrigger>
              <TabsTrigger value="available">Available Platforms</TabsTrigger>
            </TabsList>
            <TabsContent value="connected" className="mt-6">
              {isLoading ? (
                <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                  {[...Array(3)].map((_, i) => (
                    <Card key={i}>
                      <CardHeader className="pb-3">
                        <div className="flex items-start justify-between">
                          <div className="flex items-center gap-2">
                            <Skeleton className="h-5 w-5 rounded" />
                            <Skeleton className="h-4 w-20" />
                          </div>
                          <Skeleton className="h-5 w-16" />
                        </div>
                        <Skeleton className="h-4 w-24" />
                      </CardHeader>
                      <CardContent className="pb-3">
                        <div className="flex items-center gap-3">
                          <Skeleton className="h-10 w-10 rounded-full" />
                          <div className="space-y-1">
                            <Skeleton className="h-4 w-24" />
                            <Skeleton className="h-3 w-32" />
                          </div>
                        </div>
                        <Separator className="my-3" />
                        <div className="grid grid-cols-3 gap-2">
                          {[...Array(3)].map((_, j) => (
                            <div key={j} className="text-center">
                              <Skeleton className="h-4 w-8 mx-auto mb-1" />
                              <Skeleton className="h-3 w-12 mx-auto" />
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              ) : error ? (
                <div className="text-center py-8">
                  <p className="text-red-600 dark:text-red-400 mb-4">{error}</p>
                  <Button 
                    onClick={() => window.location.reload()} 
                    variant="outline"
                  >
                    Try Again
                  </Button>
                </div>
              ) : connectedCharacters.length === 0 ? (
                <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
                  <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                    <ExternalLink className="h-6 w-6 text-primary" />
                  </div>
                  <h3 className="mt-4 text-lg font-medium">No Connected Platforms</h3>
                  <p className="mt-2 text-sm text-muted-foreground">
                    You haven't connected any social media platforms yet.
                  </p>
                  <Button asChild className="mt-4">
                    <Link href="/characters/create">
                      <Plus className="mr-2 h-4 w-4" />
                      Connect Platform
                    </Link>
                  </Button>
                </div>
              ) : (
                <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                  {connectedCharacters.map((character) => 
                    character.connected_platforms.map((platform) => (
                      <Card key={`${character.character_id}-${platform.platform}`}>
                        <CardHeader className="pb-3">
                          <div className="flex items-start justify-between">
                            <div className="flex items-center gap-2">
                              <Twitter className="h-5 w-5 text-blue-500" />
                              <CardTitle className="text-base capitalize">{platform.platform}</CardTitle>
                            </div>
                            <Badge variant={platform.connection_status === "active" ? "default" : "outline"}>
                              {platform.connection_status === "active" ? "Active" : "Inactive"}
                            </Badge>
                          </div>
                          <CardDescription>@{platform.username}</CardDescription>
                        </CardHeader>
                        <CardContent className="pb-3">
                          <div className="space-y-3">
                            <div className="flex items-center gap-3">
                              <Avatar className="h-10 w-10">
                                <AvatarImage 
                                  src={platform.profile_image_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.character_name || character.character_description?.name}`} 
                                  alt={platform.display_name} 
                                />
                                <AvatarFallback>
                                  {(character.character_name || character.character_description?.name || platform.username).substring(0, 2).toUpperCase()}
                                </AvatarFallback>
                              </Avatar>
                              <div>
                                <div className="font-medium">{platform.display_name}</div>
                                <div className="text-xs text-muted-foreground">
                                  Connected {new Date(platform.connected_at).toLocaleDateString()}
                                </div>
                              </div>
                            </div>
                            
                            <div className="border-l-2 border-primary/20 pl-3">
                              <div className="text-xs text-muted-foreground">Connected Character:</div>
                              <div className="flex items-center gap-2 mt-1">
                                <Avatar className="h-6 w-6">
                                  <AvatarImage 
                                    src={`https://api.dicebear.com/7.x/personas/svg?seed=${character.character_name || character.character_description?.name}`} 
                                    alt={character.character_name || character.character_description?.name} 
                                  />
                                  <AvatarFallback className="text-xs">
                                    {(character.character_name || character.character_description?.name || "?").substring(0, 2).toUpperCase()}
                                  </AvatarFallback>
                                </Avatar>
                                <div className="text-sm font-medium">{character.character_name || character.character_description?.name || "Unknown Character"}</div>
                              </div>
                            </div>
                          </div>
                          <Separator className="my-3" />
                          <div className="grid grid-cols-3 gap-2 text-center">
                            <div>
                              <div className="text-sm font-medium">{platform.followers_count.toLocaleString()}</div>
                              <div className="text-xs text-muted-foreground">Followers</div>
                            </div>
                            <div>
                              <div className="text-sm font-medium">{platform.following_count.toLocaleString()}</div>
                              <div className="text-xs text-muted-foreground">Following</div>
                            </div>
                            <div>
                              <div className="text-sm font-medium">{platform.metrics.tweet_count.toLocaleString()}</div>
                              <div className="text-xs text-muted-foreground">Posts</div>
                            </div>
                          </div>
                          {platform.auth_error && (
                            <div className="mt-3 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-600">
                              Auth Error: {platform.last_error}
                            </div>
                          )}
                        </CardContent>
                        <CardFooter className="flex justify-between">
                          <Button 
                            variant="outline" 
                            size="sm" 
                            className="gap-1"
                            onClick={() => handleRefresh(character.character_id, platform.platform)}
                            disabled={isRefreshing === `${character.character_id}-${platform.platform}`}
                          >
                            <RefreshCw className={`h-4 w-4 ${isRefreshing === `${character.character_id}-${platform.platform}` ? 'animate-spin' : ''}`} />
                            <span>Refresh</span>
                          </Button>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon" className="h-8 w-8">
                                <MoreHorizontal className="h-4 w-4" />
                                <span className="sr-only">More options</span>
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem onClick={() => openSettings(character, platform)}>
                                <Settings className="mr-2 h-4 w-4" />
                                <span>Settings</span>
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => handleViewProfile(platform)}>
                                <ExternalLink className="mr-2 h-4 w-4" />
                                <span>View Profile</span>
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem 
                                className="text-destructive"
                                onClick={() => handleDisconnect(character.character_id, platform.platform)}
                              >
                                <Trash2 className="mr-2 h-4 w-4" />
                                <span>Disconnect</span>
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </CardFooter>
                      </Card>
                    ))
                  )}
                </div>
              )}
            </TabsContent>
            <TabsContent value="available" className="mt-6">
              {isLoading ? (
                <div className="grid gap-6 md:grid-cols-2">
                  {[...Array(2)].map((_, i) => (
                    <Card key={i}>
                      <CardHeader>
                        <div className="flex items-center gap-2">
                          <Skeleton className="h-5 w-5" />
                          <Skeleton className="h-5 w-24" />
                        </div>
                        <Skeleton className="h-4 w-full" />
                        <Skeleton className="h-4 w-3/4" />
                      </CardHeader>
                      <CardFooter>
                        <Skeleton className="h-10 w-full" />
                      </CardFooter>
                    </Card>
                  ))}
                </div>
              ) : (
                <div className="grid gap-6 md:grid-cols-2">
                  {availablePlatforms.map((platform) => (
                    <Card key={platform.name}>
                      <CardHeader>
                        <div className="flex items-center gap-2">
                          <Twitter className="h-5 w-5 text-blue-500" />
                          <CardTitle className="text-base">{platform.display_name}</CardTitle>
                        </div>
                        <CardDescription>{platform.description}</CardDescription>
                        <div className="mt-2 space-y-1">
                          <div className="text-xs text-muted-foreground">
                            <strong>Status:</strong> <Badge variant="outline" className="text-xs">{platform.status}</Badge>
                          </div>
                          <div className="text-xs text-muted-foreground">
                            <strong>Actions:</strong> {platform.supported_actions.join(', ')}
                          </div>
                        </div>
                      </CardHeader>
                      <CardFooter>
                        <Button 
                          className="w-full"
                          onClick={() => openConnectModal(platform.name)}
                        >
                          <Plus className="mr-2 h-4 w-4" />
                          Connect {platform.display_name}
                        </Button>
                      </CardFooter>
                    </Card>
                  ))}
                </div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </div>

      {/* Connect Platform Modal */}
      <Dialog open={isConnecting} onOpenChange={setIsConnecting}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Connect to {selectedPlatform}</DialogTitle>
            <DialogDescription>
              Choose a character and enter the required credentials to connect to {selectedPlatform}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-6 py-4">
            <div className="space-y-2">
              <Label htmlFor="character">Select Character *</Label>
              <Select value={selectedCharacterId || ""} onValueChange={setSelectedCharacterId}>
                <SelectTrigger>
                  <SelectValue placeholder="Choose a character to connect" />
                </SelectTrigger>
                <SelectContent>
                  {allCharacters.map((character) => (
                    <SelectItem key={character.id} value={character.id}>
                      <div className="flex items-center gap-2">
                        <Avatar className="h-6 w-6">
                          <AvatarImage 
                            src={`https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`} 
                            alt={character.name} 
                          />
                          <AvatarFallback className="text-xs">
                            {character.name.substring(0, 2).toUpperCase()}
                          </AvatarFallback>
                        </Avatar>
                        <span>{character.name}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Select which character this platform account will be connected to.
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="cookies">Cookies * (Required)</Label>
              <Textarea
                id="cookies"
                placeholder='Enter cookies as JSON array. Example:
[
  {
    "domain": ".x.com",
    "name": "auth_token",
    "value": "your_token_here",
    "path": "/",
    "secure": true,
    "httpOnly": true
  }
]'
                rows={8}
                value={platformCredentials.cookies}
                onChange={(e) => setPlatformCredentials(prev => ({
                  ...prev,
                  cookies: e.target.value
                }))}
                className="font-mono text-sm"
              />
              <p className="text-xs text-muted-foreground">
                Paste the cookies array from your browser's developer tools. This is required for authentication.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="language">Language (Optional)</Label>
                <Select
                  value={platformCredentials.language}
                  onValueChange={(value) => setPlatformCredentials(prev => ({
                    ...prev,
                    language: value
                  }))}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select language" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="en">English</SelectItem>
                    <SelectItem value="tr">Turkish</SelectItem>
                    <SelectItem value="es">Spanish</SelectItem>
                    <SelectItem value="fr">French</SelectItem>
                    <SelectItem value="de">German</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="captcha_solver">Captcha Solver (Optional)</Label>
                <Input
                  id="captcha_solver"
                  placeholder="e.g., 2captcha, anticaptcha"
                  value={platformCredentials.captcha_solver}
                  onChange={(e) => setPlatformCredentials(prev => ({
                    ...prev,
                    captcha_solver: e.target.value
                  }))}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="proxy">Proxy (Optional)</Label>
              <Input
                id="proxy"
                placeholder="http://username:password@proxy_host:port"
                value={platformCredentials.proxy}
                onChange={(e) => setPlatformCredentials(prev => ({
                  ...prev,
                  proxy: e.target.value
                }))}
              />
              <p className="text-xs text-muted-foreground">
                Format: http://username:password@host:port
              </p>
            </div>

            {selectedPlatform && availablePlatforms.find(p => p.name === selectedPlatform) && (
              <div className="border rounded-lg p-3 bg-muted/50">
                <h4 className="text-sm font-medium mb-2">Platform Requirements:</h4>
                <div className="space-y-1 text-xs text-muted-foreground">
                  {availablePlatforms.find(p => p.name === selectedPlatform)?.required_credentials.map((cred: any) => (
                    <div key={cred.name} className="flex justify-between">
                      <span className="capitalize">{cred.name}:</span>
                      <span className={cred.required ? "text-red-600" : "text-green-600"}>
                        {cred.required ? "Required" : "Optional"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setIsConnecting(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={handleConnectPlatform}
              disabled={!selectedCharacterId || !platformCredentials.cookies.trim()}
            >
              Connect Platform
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Platform Settings Modal */}
      <Dialog open={showSettings} onOpenChange={setShowSettings}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>
              Platform Settings - {selectedPlatform} 
              {selectedCharacter && ` (${selectedCharacter.character_name || selectedCharacter.character_description?.name})`}
            </DialogTitle>
            <DialogDescription>
              Update the connection settings for this platform
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-6 py-4">
            {selectedCharacter && selectedPlatform && (
              <>
                {/* Current Platform Info */}
                <div className="border rounded-lg p-4 bg-muted/50">
                  <h4 className="text-sm font-medium mb-2">Current Connection Info:</h4>
                  {selectedCharacter.connected_platforms
                    .filter(p => p.platform === selectedPlatform)
                    .map((platform) => (
                      <div key={platform.platform} className="space-y-2 text-sm">
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <span className="font-medium">Username:</span> @{platform.username}
                          </div>
                          <div>
                            <span className="font-medium">Display Name:</span> {platform.display_name}
                          </div>
                          <div>
                            <span className="font-medium">Status:</span> 
                            <Badge variant={platform.connection_status === "active" ? "default" : "outline"} className="ml-2">
                              {platform.connection_status}
                            </Badge>
                          </div>
                          <div>
                            <span className="font-medium">Cookies Count:</span> {platform.cookies_count}
                          </div>
                          <div>
                            <span className="font-medium">Followers:</span> {platform.followers_count.toLocaleString()}
                          </div>
                          <div>
                            <span className="font-medium">Following:</span> {platform.following_count.toLocaleString()}
                          </div>
                        </div>
                        {platform.auth_error && (
                          <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-600">
                            <strong>Error:</strong> {platform.last_error}
                          </div>
                        )}
                      </div>
                    ))
                  }
                </div>

                {/* Update Settings Form */}
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="cookies">Cookies * (Required)</Label>
                    <Textarea
                      id="cookies"
                      placeholder='Enter cookies as JSON array...'
                      rows={8}
                      value={platformCredentials.cookies}
                      onChange={(e) => setPlatformCredentials(prev => ({
                        ...prev,
                        cookies: e.target.value
                      }))}
                      className="font-mono text-xs"
                    />
                    <p className="text-xs text-muted-foreground">
                      Update the cookies array from your browser's developer tools.
                    </p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="language">Language</Label>
                      <Select
                        value={platformCredentials.language}
                        onValueChange={(value) => setPlatformCredentials(prev => ({
                          ...prev,
                          language: value
                        }))}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select language" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="en">English</SelectItem>
                          <SelectItem value="tr">Turkish</SelectItem>
                          <SelectItem value="es">Spanish</SelectItem>
                          <SelectItem value="fr">French</SelectItem>
                          <SelectItem value="de">German</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="captcha_solver">Captcha Solver</Label>
                      <Input
                        id="captcha_solver"
                        placeholder="e.g., 2captcha, anticaptcha"
                        value={platformCredentials.captcha_solver}
                        onChange={(e) => setPlatformCredentials(prev => ({
                          ...prev,
                          captcha_solver: e.target.value
                        }))}
                      />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="proxy">Proxy</Label>
                    <Input
                      id="proxy"
                      placeholder="http://username:password@proxy_host:port"
                      value={platformCredentials.proxy}
                      onChange={(e) => setPlatformCredentials(prev => ({
                        ...prev,
                        proxy: e.target.value
                      }))}
                    />
                    <p className="text-xs text-muted-foreground">
                      Format: http://username:password@host:port
                    </p>
                  </div>
                </div>
              </>
            )}
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowSettings(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={() => selectedCharacter && selectedPlatform && handleUpdateSettings(selectedCharacter.character_id, selectedPlatform)}
              disabled={!platformCredentials.cookies.trim()}
            >
              Update Settings
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
