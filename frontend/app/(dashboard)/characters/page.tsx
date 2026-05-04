"use client"

import { useState, useEffect } from "react"
import {
  ArrowUpDown,
  Filter,
  MessageSquare,
  MoreHorizontal,
  Plus,
  Search,
  Share2,
  Trash2,
  Twitter,
  User,
} from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { Skeleton } from "@/components/ui/skeleton"
import { toast } from "sonner"

interface Character {
  id: string
  name: string
  personality: string | Record<string, any>
  avatar_url: string | null
  is_active: boolean
  last_interaction: string | null
  created_at: string
  updated_at: string
  social_platforms?: string[]
}

const getPlatformIcon = (platform: string) => {
  switch (platform.toLowerCase()) {
    case 'twitter':
      return <Twitter className="h-4 w-4" />
    default:
      return null
  }
}

const renderPlatformLogos = (platforms: string[] | undefined) => {
  if (!platforms || platforms.length === 0) return null
  
  return (
    <div className="flex items-center gap-1">
      {platforms.map((platform, index) => (
        <Badge key={index} variant="outline" className="h-6 px-2 py-0">
          <div className="flex items-center gap-1">
            {getPlatformIcon(platform)}
            <span className="text-xs capitalize">{platform}</span>
          </div>
        </Badge>
      ))}
    </div>
  )
}

export default function CharactersPage() {
  const [characters, setCharacters] = useState<Character[]>([])
  const [searchQuery, setSearchQuery] = useState("")
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid")
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deletingCharacterId, setDeletingCharacterId] = useState<string | null>(null)
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [characterToDelete, setCharacterToDelete] = useState<Character | null>(null)
  const { isAuthenticated } = useAuth()

  // Load characters on component mount
  useEffect(() => {
    const fetchCharacters = async () => {
      if (!isAuthenticated) {
        setIsLoading(false)
        return
      }

      try {
        const response = await api.getCharacters()
        if (response.success && response.data) {
          setCharacters(response.data)
        } else {
          setError(response.error || 'Failed to load characters')
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred')
      } finally {
        setIsLoading(false)
      }
    }

    fetchCharacters()
  }, [isAuthenticated])

  // Handle character deletion dialog
  const handleDeleteClick = (character: Character) => {
    setCharacterToDelete(character)
    setShowDeleteDialog(true)
  }

  // Handle character deletion
  const handleDeleteCharacter = async () => {
    if (!characterToDelete) return

    setDeletingCharacterId(characterToDelete.id)
    
    try {
      const response = await api.deleteCharacter(characterToDelete.id)
      if (response.success) {
        // Remove the character from the local state
        setCharacters(prev => prev.filter(char => char.id !== characterToDelete.id))
        toast.success('Character deleted successfully')
        setShowDeleteDialog(false)
        setCharacterToDelete(null)
      } else {
        toast.error(response.error || 'Failed to delete character')
      }
    } catch (err) {
      toast.error('An error occurred while deleting the character')
      console.error('Delete character error:', err)
    } finally {
      setDeletingCharacterId(null)
    }
  }

  // Filter characters based on search query
  const filteredCharacters = characters.filter(
    (character) => {
      const personalityText = typeof character.personality === 'string' 
        ? character.personality 
        : ''
      return character.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        personalityText.toLowerCase().includes(searchQuery.toLowerCase())
    }
  )

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Characters" }
        ]}
      >
        <Button asChild size="sm" className="h-8 gap-1">
          <Link href="/characters/create">
            <Plus className="h-4 w-4" />
            <span>New Character</span>
          </Link>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center">
          <div className="relative flex-1 md:max-w-sm">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search characters..."
              className="pl-8"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" className="h-9 gap-1">
              <Filter className="h-4 w-4" />
              <span>Filter</span>
            </Button>
            <Button variant="outline" size="sm" className="h-9 gap-1">
              <ArrowUpDown className="h-4 w-4" />
              <span>Sort</span>
            </Button>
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
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {[...Array(6)].map((_, i) => (
                <Card key={i} className="overflow-hidden">
                  <CardHeader className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <Skeleton className="h-10 w-10 rounded-full" />
                        <div className="space-y-1">
                          <Skeleton className="h-4 w-24" />
                          <Skeleton className="h-3 w-32" />
                        </div>
                      </div>
                      <Skeleton className="h-8 w-8" />
                    </div>
                  </CardHeader>
                  <CardContent className="p-4 pt-0">
                    <div className="flex gap-2">
                      <Skeleton className="h-5 w-16" />
                      <Skeleton className="h-5 w-20" />
                    </div>
                  </CardContent>
                  <CardFooter className="flex justify-between border-t p-4">
                    <Skeleton className="h-4 w-20" />
                    <Skeleton className="h-4 w-16" />
                  </CardFooter>
                </Card>
              ))}
            </div>
          ) : error ? (
            <div className="mt-10 flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
              <User className="h-10 w-10 text-muted-foreground" />
              <h3 className="mt-4 text-lg font-medium">Failed to load characters</h3>
              <p className="mt-2 text-sm text-muted-foreground">{error}</p>
              <Button onClick={() => window.location.reload()} className="mt-6">
                Try Again
              </Button>
            </div>
          ) : viewMode === "grid" ? (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {filteredCharacters.map((character) => (
                <Card key={character.id} className="overflow-hidden">
                  <CardHeader className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <Avatar className="h-10 w-10">
                          <AvatarImage
                            src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`}
                            alt={character.name}
                          />
                          <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                        </Avatar>
                        <div>
                          <CardTitle className="text-base">{character.name}</CardTitle>
                          <CardDescription className="text-xs">
                            {typeof character.personality === 'string' 
                              ? character.personality 
                              : 'AI Character'
                            }
                          </CardDescription>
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
                          <DropdownMenuItem asChild>
                            <Link href={`/characters/${character.id}`}>
                              <User className="mr-2 h-4 w-4" />
                              <span>View Profile</span>
                            </Link>
                          </DropdownMenuItem>
                          <DropdownMenuItem asChild>
                            <Link href={`/chat?character=${character.id}`}>
                              <MessageSquare className="mr-2 h-4 w-4" />
                              <span>Chat</span>
                            </Link>
                          </DropdownMenuItem>
                          <DropdownMenuItem>
                            <Share2 className="mr-2 h-4 w-4" />
                            <span>Share</span>
                          </DropdownMenuItem>
                          <DropdownMenuSeparator />
                          <DropdownMenuItem 
                            className="text-destructive"
                            onClick={() => handleDeleteClick(character)}
                            disabled={deletingCharacterId === character.id}
                          >
                            <Trash2 className="mr-2 h-4 w-4" />
                            <span>{deletingCharacterId === character.id ? 'Deleting...' : 'Delete'}</span>
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  </CardHeader>
                  <CardContent className="p-4 pt-0">
                    <div className="flex flex-wrap gap-2">
                      <Badge variant={character.is_active ? "default" : "outline"}>
                        {character.is_active ? "Active" : "Inactive"}
                      </Badge>
                      {renderPlatformLogos(character.social_platforms)}
                      {character.last_interaction && (
                        <Badge variant="outline" className="text-xs">
                          Last: {new Date(character.last_interaction).toLocaleDateString()}
                        </Badge>
                      )}
                    </div>
                  </CardContent>
                  <CardFooter className="flex justify-between border-t p-4">
                    <div className="flex items-center gap-1 text-sm text-muted-foreground">
                      <MessageSquare className="h-4 w-4" />
                      <span>Chat</span>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      Created {new Date(character.created_at).toLocaleDateString()}
                    </div>
                  </CardFooter>
                </Card>
              ))}
            </div>
          ) : (
            <div className="rounded-lg border">
              <div className="flex flex-col">
                {filteredCharacters.map((character) => (
                  <div key={character.id} className="flex items-center justify-between border-b p-4 last:border-0">
                    <div className="flex items-center gap-4">
                      <Avatar className="h-10 w-10">
                        <AvatarImage
                          src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`}
                          alt={character.name}
                        />
                        <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                      </Avatar>
                      <div>
                        <div className="font-medium">{character.name}</div>
                        <div className="text-sm text-muted-foreground">
                          {typeof character.personality === 'string' 
                            ? character.personality 
                            : 'AI Character'
                          }
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="hidden md:flex items-center gap-2">
                        <Badge variant={character.is_active ? "default" : "outline"}>
                          {character.is_active ? "Active" : "Inactive"}
                        </Badge>
                        {renderPlatformLogos(character.social_platforms)}
                        {character.last_interaction && (
                          <Badge variant="outline" className="text-xs">
                            Last: {new Date(character.last_interaction).toLocaleDateString()}
                          </Badge>
                        )}
                      </div>
                      <div className="hidden md:flex items-center gap-4">
                        <div className="text-xs text-muted-foreground">
                          Created {new Date(character.created_at).toLocaleDateString()}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button asChild variant="outline" size="sm" className="h-8">
                          <Link href={`/chat?character=${character.id}`}>
                            <MessageSquare className="sm:mr-2 h-4 w-4" />
                            <span className="hidden sm:inline">Chat</span>
                          </Link>
                        </Button>
                        <Button asChild variant="outline" size="sm" className="h-8">
                          <Link href={`/characters/${character.id}`}>
                            <User className="sm:mr-2 h-4 w-4" />
                            <span className="hidden sm:inline">View</span>
                          </Link>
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
                              <Share2 className="mr-2 h-4 w-4" />
                              <span>Share</span>
                            </DropdownMenuItem>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem 
                              className="text-destructive"
                              onClick={() => handleDeleteClick(character)}
                              disabled={deletingCharacterId === character.id}
                            >
                              <Trash2 className="mr-2 h-4 w-4" />
                              <span>{deletingCharacterId === character.id ? 'Deleting...' : 'Delete'}</span>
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

          {filteredCharacters.length === 0 && (
            <div className="mt-10 flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
              <User className="h-10 w-10 text-muted-foreground" />
              <h3 className="mt-4 text-lg font-medium">No characters found</h3>
              <p className="mt-2 text-sm text-muted-foreground">
                {searchQuery ? "Try a different search term or" : "Get started by"} creating a new character.
              </p>
              <Button asChild className="mt-6">
                <Link href="/characters/create">
                  <Plus className="mr-2 h-4 w-4" />
                  Create Character
                </Link>
              </Button>
            </div>
          )}
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Character</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this character? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          {characterToDelete && (
            <div className="py-4">
              <div className="flex items-center gap-3">
                <Avatar className="h-10 w-10">
                  <AvatarImage
                    src={characterToDelete.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${characterToDelete.name}`}
                    alt={characterToDelete.name}
                  />
                  <AvatarFallback>{characterToDelete.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div>
                  <div className="font-medium">{characterToDelete.name}</div>
                  <div className="text-sm text-muted-foreground">
                    {typeof characterToDelete.personality === 'string' 
                      ? characterToDelete.personality 
                      : 'AI Character'
                    }
                  </div>
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowDeleteDialog(false)
                setCharacterToDelete(null)
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteCharacter}
              disabled={deletingCharacterId === characterToDelete?.id}
            >
              {deletingCharacterId === characterToDelete?.id ? "Deleting..." : "Delete Character"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
