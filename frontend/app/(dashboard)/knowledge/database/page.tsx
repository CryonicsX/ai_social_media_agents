"use client"

import { useState, useEffect } from "react"
import { MoreHorizontal, Search, Trash2, AlertTriangle, Calendar, User, Tag, Eye, Loader2, Grid, List } from "lucide-react"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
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
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "sonner"

interface Character {
  id: string
  name: string
  avatar_url: string | null
}

interface Memory {
  memory_id: string
  content: string
  source: string
  importance: number
  tags: string[]
  timestamp: string
  character_id: string
}

interface CharacterWithMemories {
  character: Character
  memories: Memory[]
  total: number
}

export default function KnowledgeDatabasePage() {
  const { token } = useAuth()
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [viewMode, setViewMode] = useState<"table" | "cards">("table")
  const [charactersData, setCharactersData] = useState<CharacterWithMemories[]>([])
  const [characters, setCharacters] = useState<Character[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [selectedMemory, setSelectedMemory] = useState<Memory | null>(null)
  const [selectedCharacterForMemory, setSelectedCharacterForMemory] = useState<Character | null>(null)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const [memoryToDelete, setMemoryToDelete] = useState<{ memory: Memory; character: Character } | null>(null)
  const [isDeleting, setIsDeleting] = useState(false)
  const [isDeleteAllDialogOpen, setIsDeleteAllDialogOpen] = useState(false)
  const [characterToDeleteAll, setCharacterToDeleteAll] = useState<Character | null>(null)

  // Fetch characters
  useEffect(() => {
    const fetchCharacters = async () => {
      try {
        const response = await api.getCharacters()
        if (response.success && response.data) {
          setCharacters(response.data)
        }
      } catch (error) {
        console.error("Failed to fetch characters:", error)
        toast.error("Failed to load characters")
      }
    }

    if (token) {
      fetchCharacters()
    }
  }, [token])

  // Fetch memories for all characters
  useEffect(() => {
    const fetchAllMemories = async () => {
      if (!characters.length || !token) return
      
      setIsLoading(true)
      try {
        const charactersWithMemories: CharacterWithMemories[] = []
        
        for (const character of characters) {
          try {
            const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${character.id}`, {
              headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
              }
            })
            
            if (response.ok) {
              const data = await response.json()
              if (data.success) {
                charactersWithMemories.push({
                  character,
                  memories: data.items || [],
                  total: data.total || 0
                })
              }
            }
          } catch (error) {
            console.error(`Failed to fetch memories for ${character.name}:`, error)
          }
        }
        
        setCharactersData(charactersWithMemories)
      } catch (error) {
        console.error("Failed to fetch memories:", error)
        toast.error("Failed to load knowledge data")
      } finally {
        setIsLoading(false)
      }
    }

    fetchAllMemories()
  }, [characters, token])

  // Get all memories in a flat list for table view
  const getAllMemories = () => {
    const allMemories: Array<Memory & { character: Character }> = []
    
    charactersData.forEach(({ character, memories }) => {
      memories.forEach(memory => {
        allMemories.push({ ...memory, character })
      })
    })
    
    return allMemories
  }

  // Filter data based on search and character selection
  const getFilteredData = () => {
    let filteredCharactersData = charactersData

    // Filter by character if specific one selected
    if (selectedCharacter !== "all") {
      filteredCharactersData = charactersData.filter(data => data.character.id === selectedCharacter)
    }

    // Filter by search query
    if (searchQuery) {
      filteredCharactersData = filteredCharactersData.map(data => ({
        ...data,
        memories: data.memories.filter(memory => 
          memory.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
          memory.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))
        )
      }))
    }

    return filteredCharactersData
  }

  const getFilteredMemories = () => {
    const allMemories = getAllMemories()
    
    let filtered = allMemories

    // Filter by character if specific one selected
    if (selectedCharacter !== "all") {
      filtered = filtered.filter(memory => memory.character.id === selectedCharacter)
    }

    // Filter by search query
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      filtered = filtered.filter(memory => 
        memory.content.toLowerCase().includes(query) ||
        memory.tags.some(tag => tag.toLowerCase().includes(query)) ||
        memory.memory_id.toLowerCase().includes(query) ||
        memory.source.toLowerCase().includes(query)
      )
    }

    return filtered
  }

  const filteredData = getFilteredData()
  const filteredMemories = getFilteredMemories()

  const handleDeleteMemory = async () => {
    if (!memoryToDelete || !token) return
    
    setIsDeleting(true)
    try {
      const response = await fetch(
        `http://localhost:8000/api/v1/knowledge/characters/${memoryToDelete.character.id}/items/${memoryToDelete.memory.memory_id}`,
        {
          method: 'DELETE',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )
      
      if (response.ok) {
        // Update local state
        setCharactersData(prev => prev.map(data => 
          data.character.id === memoryToDelete.character.id
            ? {
                ...data,
                memories: data.memories.filter(m => m.memory_id !== memoryToDelete.memory.memory_id),
                total: data.total - 1
              }
            : data
        ))
        
        toast.success("Memory deleted successfully")
        setIsDeleteDialogOpen(false)
        setMemoryToDelete(null)
      } else {
        throw new Error("Failed to delete memory")
      }
    } catch (error) {
      console.error("Delete error:", error)
      toast.error("Failed to delete memory")
    } finally {
      setIsDeleting(false)
    }
  }

  const handleDeleteAllMemories = async () => {
    if (!characterToDeleteAll || !token) return
    
    setIsDeleting(true)
    try {
      const response = await fetch(
        `http://localhost:8000/api/v1/knowledge/characters/${characterToDeleteAll.id}/items`,
        {
          method: 'DELETE',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      )
      
      if (response.ok) {
        // Update local state
        setCharactersData(prev => prev.map(data => 
          data.character.id === characterToDeleteAll.id
            ? { ...data, memories: [], total: 0 }
            : data
        ))
        
        toast.success(`All memories deleted for ${characterToDeleteAll.name}`)
        setIsDeleteAllDialogOpen(false)
        setCharacterToDeleteAll(null)
      } else {
        throw new Error("Failed to delete all memories")
      }
    } catch (error) {
      console.error("Delete all error:", error)
      toast.error("Failed to delete all memories")
    } finally {
      setIsDeleting(false)
    }
  }

  const openDeleteDialog = (memory: Memory, character: Character) => {
    setMemoryToDelete({ memory, character })
    setIsDeleteDialogOpen(true)
  }

  const openDeleteAllDialog = (character: Character) => {
    setCharacterToDeleteAll(character)
    setIsDeleteAllDialogOpen(true)
  }

  const openMemoryDetail = (memory: Memory, character: Character) => {
    setSelectedMemory(memory)
    setSelectedCharacterForMemory(character)
  }

  if (isLoading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Knowledge", href: "/knowledge" },
            { title: "Database" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-7xl space-y-6">
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-64 w-full" />
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Knowledge", href: "/knowledge" },
          { title: "Database" }
        ]}
      />

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-7xl space-y-6">
          
          {/* Summary Stats */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Characters</CardTitle>
                <User className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{characters.length}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Memories</CardTitle>
                <Tag className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{getAllMemories().length}</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Filtered Results</CardTitle>
                <Search className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{filteredMemories.length}</div>
              </CardContent>
            </Card>
          </div>

          {/* Filters and Controls */}
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
              <div className="relative flex-1 min-w-64">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search content, tags, memory ID, or source..."
                  className="pl-8"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                <SelectTrigger className="w-full sm:w-[200px]">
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
            </div>
            
            <div className="flex items-center gap-2">
              <Tabs value={viewMode} onValueChange={(value) => setViewMode(value as "table" | "cards")}>
                <TabsList>
                  <TabsTrigger value="table" className="flex items-center gap-1">
                    <List className="h-4 w-4" />
                    Table
                  </TabsTrigger>
                  <TabsTrigger value="cards" className="flex items-center gap-1">
                    <Grid className="h-4 w-4" />
                    Cards
                  </TabsTrigger>
                </TabsList>
              </Tabs>
            </div>
          </div>

          {/* Content */}
          {viewMode === "table" ? (
            <Card>
              <CardHeader>
                <CardTitle>Knowledge Memories</CardTitle>
                <CardDescription>
                  {filteredMemories.length} memories found
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {filteredMemories.length === 0 ? (
                    <div className="flex items-center justify-center h-32 text-center">
                      <div>
                        <p className="text-sm text-muted-foreground">
                          {searchQuery ? "No memories found matching your search." : "No memories found."}
                        </p>
                        {searchQuery && (
                          <p className="text-xs text-muted-foreground mt-1">
                            Try searching for content, tags, memory ID, or source
                          </p>
                        )}
                      </div>
                    </div>
                  ) : (
                    filteredMemories.map((memory) => (
                      <div key={memory.memory_id} className="border rounded-lg p-4 hover:bg-muted/50 transition-colors">
                        <div className="flex items-start justify-between">
                          <div className="flex-1 space-y-3">
                            {/* Header with Character and Importance */}
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-3">
                                <Avatar className="h-8 w-8">
                                  <AvatarImage 
                                    src={memory.character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${memory.character.name}`} 
                                    alt={memory.character.name} 
                                  />
                                  <AvatarFallback>{memory.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                                </Avatar>
                                <div>
                                  <h3 className="font-medium text-sm">{memory.character.name}</h3>
                                  <p className="text-xs text-muted-foreground">
                                    {new Date(memory.timestamp).toLocaleDateString()}
                                  </p>
                                </div>
                              </div>
                              <div className="flex items-center gap-2">
                                <Badge variant={memory.importance > 7 ? "default" : "outline"}>
                                  {memory.importance}/10
                                </Badge>
                                <DropdownMenu>
                                  <DropdownMenuTrigger asChild>
                                    <Button variant="ghost" size="icon" className="h-8 w-8">
                                      <MoreHorizontal className="h-4 w-4" />
                                      <span className="sr-only">More options</span>
                                    </Button>
                                  </DropdownMenuTrigger>
                                  <DropdownMenuContent align="end">
                                    <DropdownMenuItem onClick={() => openMemoryDetail(memory, memory.character)}>
                                      <Eye className="mr-2 h-4 w-4" />
                                      View Details
                                    </DropdownMenuItem>
                                    <DropdownMenuSeparator />
                                    <DropdownMenuItem 
                                      className="text-destructive"
                                      onClick={() => openDeleteDialog(memory, memory.character)}
                                    >
                                      <Trash2 className="mr-2 h-4 w-4" />
                                      Delete
                                    </DropdownMenuItem>
                                  </DropdownMenuContent>
                                </DropdownMenu>
                              </div>
                            </div>

                            {/* Content */}
                            <div className="space-y-2">
                              <p className="text-sm leading-relaxed line-clamp-3">{memory.content}</p>
                            </div>

                            {/* Footer with Source, Tags, and Memory ID */}
                            <div className="flex flex-wrap items-center gap-3 text-xs">
                              <div className="flex items-center gap-1">
                                <span className="text-muted-foreground">Source:</span>
                                <Badge variant="secondary" className="text-xs max-w-48">
                                  <span className="truncate" title={memory.source}>
                                    {memory.source}
                                  </span>
                                </Badge>
                              </div>
                              
                              {memory.tags.length > 0 && (
                                <div className="flex items-center gap-1">
                                  <span className="text-muted-foreground">Tags:</span>
                                  <div className="flex flex-wrap gap-1">
                                    {memory.tags.slice(0, 3).map((tag) => (
                                      <Badge key={tag} variant="outline" className="text-xs">
                                        {tag}
                                      </Badge>
                                    ))}
                                    {memory.tags.length > 3 && (
                                      <Badge variant="outline" className="text-xs">
                                        +{memory.tags.length - 3} more
                                      </Badge>
                                    )}
                                  </div>
                                </div>
                              )}
                              
                              <div className="flex items-center gap-1 ml-auto">
                                <span className="text-muted-foreground">ID:</span>
                                <code className="text-xs bg-muted px-1 py-0.5 rounded font-mono">
                                  {memory.memory_id.substring(0, 8)}...
                                </code>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </CardContent>
            </Card>
          ) : (
            /* Cards View - Grouped by Character */
            <div className="space-y-8">
              {filteredData.map(({ character, memories, total }) => {
                if (searchQuery && memories.length === 0) return null

                return (
                  <Card key={character.id}>
                    <CardHeader>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <Avatar className="h-10 w-10">
                            <AvatarImage 
                              src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`} 
                              alt={character.name} 
                            />
                            <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                          </Avatar>
                          <div>
                            <CardTitle className="text-xl">{character.name}</CardTitle>
                            <p className="text-sm text-muted-foreground">
                              {memories.length} memories {searchQuery && memories.length !== total && `(${total} total)`}
                            </p>
                          </div>
                        </div>
                        {total > 0 && (
                          <Button 
                            variant="outline" 
                            size="sm" 
                            className="text-destructive hover:text-destructive"
                            onClick={() => openDeleteAllDialog(character)}
                          >
                            <Trash2 className="h-4 w-4 mr-2" />
                            Delete All
                          </Button>
                        )}
                      </div>
                    </CardHeader>
                    <CardContent>
                      {memories.length === 0 ? (
                        <div className="flex items-center justify-center h-24 text-sm text-muted-foreground">
                          {searchQuery ? `No memories found matching "${searchQuery}"` : `No memories found for ${character.name}`}
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                          {memories.map((memory) => (
                            <Card key={memory.memory_id} className="overflow-hidden">
                              <CardHeader className="p-4">
                                <div className="flex items-start justify-between">
                                  <div className="flex items-center gap-2">
                                    <Badge variant={memory.importance > 7 ? "default" : "outline"}>
                                      {memory.importance}/10
                                    </Badge>
                                    <Badge variant="secondary" className="text-xs">
                                      {memory.source}
                                    </Badge>
                                  </div>
                                  <DropdownMenu>
                                    <DropdownMenuTrigger asChild>
                                      <Button variant="ghost" size="icon" className="h-8 w-8">
                                        <MoreHorizontal className="h-4 w-4" />
                                        <span className="sr-only">More options</span>
                                      </Button>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent align="end">
                                      <DropdownMenuItem onClick={() => openMemoryDetail(memory, character)}>
                                        <Eye className="mr-2 h-4 w-4" />
                                        View Details
                                      </DropdownMenuItem>
                                      <DropdownMenuSeparator />
                                      <DropdownMenuItem 
                                        className="text-destructive"
                                        onClick={() => openDeleteDialog(memory, character)}
                                      >
                                        <Trash2 className="mr-2 h-4 w-4" />
                                        Delete
                                      </DropdownMenuItem>
                                    </DropdownMenuContent>
                                  </DropdownMenu>
                                </div>
                              </CardHeader>
                              <CardContent className="p-4 pt-0">
                                <p className="text-sm line-clamp-4 mb-3">{memory.content}</p>
                                
                                {memory.tags.length > 0 && (
                                  <div className="flex flex-wrap gap-1 mb-3">
                                    {memory.tags.slice(0, 3).map((tag) => (
                                      <Badge key={tag} variant="outline" className="text-xs">
                                        {tag}
                                      </Badge>
                                    ))}
                                    {memory.tags.length > 3 && (
                                      <Badge variant="outline" className="text-xs">
                                        +{memory.tags.length - 3} more
                                      </Badge>
                                    )}
                                  </div>
                                )}
                                
                                <div className="space-y-2">
                                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                                    <div className="flex items-center gap-1">
                                      <Calendar className="h-3 w-3" />
                                      {new Date(memory.timestamp).toLocaleDateString()}
                                    </div>
                                    <div className="flex items-center gap-1">
                                      <span>ID:</span>
                                      <code className="bg-muted px-1 py-0.5 rounded font-mono">
                                        {memory.memory_id.substring(0, 8)}...
                                      </code>
                                    </div>
                                  </div>
                                  
                                  <div className="pt-2 border-t">
                                    <div className="flex items-center gap-1 text-xs">
                                      <span className="text-muted-foreground">Source:</span>
                                      <Badge variant="secondary" className="text-xs max-w-32">
                                        <span className="truncate" title={memory.source}>
                                          {memory.source}
                                        </span>
                                      </Badge>
                                    </div>
                                  </div>
                                </div>
                              </CardContent>
                            </Card>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                )
              })}

              {filteredData.length === 0 && (
                <Card>
                  <CardContent className="flex items-center justify-center h-32">
                    <p className="text-sm text-muted-foreground">
                      {searchQuery ? "No memories found matching your search." : "No characters with memories found."}
                    </p>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Memory Detail Dialog */}
      <Dialog open={!!selectedMemory} onOpenChange={(open) => !open && setSelectedMemory(null)}>
        <DialogContent className="sm:max-w-[600px]">
          <DialogHeader>
            <DialogTitle>Memory Details</DialogTitle>
            <DialogDescription>
              {selectedCharacterForMemory && `Memory from ${selectedCharacterForMemory.name}`}
            </DialogDescription>
          </DialogHeader>
          {selectedMemory && selectedCharacterForMemory && (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <Avatar className="h-8 w-8">
                  <AvatarImage 
                    src={selectedCharacterForMemory.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacterForMemory.name}`} 
                    alt={selectedCharacterForMemory.name} 
                  />
                  <AvatarFallback>{selectedCharacterForMemory.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <div className="flex-1">
                  <div className="font-medium">{selectedCharacterForMemory.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {new Date(selectedMemory.timestamp).toLocaleString()}
                  </div>
                </div>
                <Badge variant={selectedMemory.importance > 7 ? "default" : "outline"}>
                  {selectedMemory.importance}/10
                </Badge>
              </div>
              
              <Separator />
              
              <div>
                <Label className="text-sm font-medium">Content</Label>
                <div className="mt-1 rounded-md border p-3 text-sm max-h-64 overflow-y-auto">
                  {selectedMemory.content}
                </div>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-sm font-medium">Source</Label>
                  <Badge variant="outline" className="mt-1">
                    {selectedMemory.source}
                  </Badge>
                </div>
                <div>
                  <Label className="text-sm font-medium">Memory ID</Label>
                  <div className="mt-1 text-xs text-muted-foreground font-mono">
                    {selectedMemory.memory_id}
                  </div>
                </div>
              </div>
              
              {selectedMemory.tags.length > 0 && (
                <div>
                  <Label className="flex items-center gap-1 text-sm font-medium">
                    <Tag className="h-4 w-4" />
                    Tags
                  </Label>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {selectedMemory.tags.map((tag) => (
                      <Badge key={tag} variant="secondary">
                        {tag}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
          <DialogFooter className="flex justify-between sm:justify-between">
            <Button 
              variant="outline" 
              className="text-destructive"
              onClick={() => {
                if (selectedMemory && selectedCharacterForMemory) {
                  setSelectedMemory(null)
                  openDeleteDialog(selectedMemory, selectedCharacterForMemory)
                }
              }}
            >
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
            <Button variant="outline" onClick={() => setSelectedMemory(null)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Memory Dialog */}
      <Dialog open={isDeleteDialogOpen} onOpenChange={setIsDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Memory</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this memory? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsDeleteDialogOpen(false)} disabled={isDeleting}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteMemory} disabled={isDeleting}>
              {isDeleting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete All Memories Dialog */}
      <Dialog open={isDeleteAllDialogOpen} onOpenChange={setIsDeleteAllDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-destructive" />
              Delete All Memories
            </DialogTitle>
            <DialogDescription>
              Are you sure you want to delete ALL memories for {characterToDeleteAll?.name}? 
              This will permanently remove all knowledge data and cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsDeleteAllDialogOpen(false)} disabled={isDeleting}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteAllMemories} disabled={isDeleting}>
              {isDeleting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete All
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}