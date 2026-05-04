"use client"

import { useState, useEffect } from "react"
import { Calendar, Filter, MessageSquare, MoreHorizontal, Plus, Search, Trash2 } from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Skeleton } from "@/components/ui/skeleton"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "sonner"

interface Conversation {
  id: string
  character_id: string
  character_name: string
  last_message: string
  last_message_time: string
  message_count: number
  is_active: boolean
  created_at: string
}

export default function ConversationsPage() {
  const { isAuthenticated } = useAuth()
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [selectedStatus, setSelectedStatus] = useState<string>("all")

  useEffect(() => {
    const fetchConversations = async () => {
      if (!isAuthenticated) {
        setIsLoading(false)
        return
      }

      try {
        const response = await api.getAllConversations()
        if (response.success) {
          setConversations(response.data || [])
        } else {
          setError(response.error || 'Failed to fetch conversations')
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred')
      } finally {
        setIsLoading(false)
      }
    }

    fetchConversations()
  }, [isAuthenticated])

  // Get unique characters for filter
  const uniqueCharacters = conversations.reduce((acc: Array<{id: string, name: string}>, conv) => {
    if (conv.character_id && conv.character_name && !acc.find(char => char.id === conv.character_id)) {
      acc.push({ id: conv.character_id, name: conv.character_name })
    }
    return acc
  }, [])

  // Filter conversations based on search query and filters
  const filteredConversations = conversations.filter(
    (conversation) =>
      ((conversation.last_message?.toLowerCase() || "").includes(searchQuery.toLowerCase()) ||
        (conversation.character_name?.toLowerCase() || "").includes(searchQuery.toLowerCase())) &&
      (selectedCharacter === "all" || conversation.character_id === selectedCharacter) &&
      (selectedStatus === "all" ||
        (selectedStatus === "active" && conversation.is_active) ||
        (selectedStatus === "closed" && !conversation.is_active)),
  )

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Characters", href: "/characters" },
          { title: "Conversations" }
        ]}
      >
        <Button asChild size="sm" className="h-8 gap-1">
          <Link href="/chat">
            <Plus className="h-4 w-4" />
            <span>New Conversation</span>
          </Link>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div>
            <h1 className="text-2xl font-bold">Conversations</h1>
            <p className="text-muted-foreground">View and manage your conversations with AI characters</p>
          </div>

          <Card>
            <CardHeader className="pb-3">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle>All Conversations</CardTitle>
                  <CardDescription>
                    {filteredConversations.length} conversation{filteredConversations.length !== 1 ? "s" : ""} found
                  </CardDescription>
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <div className="relative">
                    <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                    <Input
                      placeholder="Search conversations..."
                      className="pl-8 w-full sm:w-[250px]"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                    />
                  </div>
                  <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                    <SelectTrigger className="w-full sm:w-[180px]">
                      <SelectValue placeholder="All Characters" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Characters</SelectItem>
                      {uniqueCharacters.map((character) => (
                        <SelectItem key={character.id} value={character.id}>
                          {character.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Select value={selectedStatus} onValueChange={setSelectedStatus}>
                    <SelectTrigger className="w-full sm:w-[150px]">
                      <SelectValue placeholder="All Status" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Status</SelectItem>
                      <SelectItem value="active">Active</SelectItem>
                      <SelectItem value="closed">Closed</SelectItem>
                    </SelectContent>
                  </Select>
                  <Button variant="outline" size="sm" className="h-9 gap-1">
                    <Filter className="h-4 w-4" />
                    <span>Filter</span>
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="space-y-4">
                  {[...Array(5)].map((_, i) => (
                    <div key={i} className="flex items-center space-x-4 p-4">
                      <Skeleton className="h-8 w-8 rounded-full" />
                      <div className="space-y-2 flex-1">
                        <Skeleton className="h-4 w-[200px]" />
                        <Skeleton className="h-4 w-[300px]" />
                      </div>
                      <Skeleton className="h-8 w-[100px]" />
                    </div>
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
              ) : (
                <div className="rounded-md border">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Character</TableHead>
                        <TableHead>Last Message</TableHead>
                        <TableHead>Messages</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Created</TableHead>
                        <TableHead>Last Updated</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {filteredConversations.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={7} className="h-24 text-center">
                            {conversations.length === 0 ? "No conversations yet. Start a conversation with a character!" : "No conversations found."}
                          </TableCell>
                        </TableRow>
                      ) : (
                        filteredConversations.map((conversation) => (
                          <TableRow key={conversation.id}>
                            <TableCell>
                              <div className="flex items-center gap-2">
                                <Avatar className="h-8 w-8">
                                  <AvatarImage
                                    src={`https://api.dicebear.com/7.x/personas/svg?seed=${conversation.character_name || "unknown"}`}
                                    alt={conversation.character_name || "Unknown Character"}
                                  />
                                  <AvatarFallback>
                                    {(conversation.character_name || "??").substring(0, 2).toUpperCase()}
                                  </AvatarFallback>
                                </Avatar>
                                <span className="font-medium">{conversation.character_name || "Unknown Character"}</span>
                              </div>
                            </TableCell>
                            <TableCell className="max-w-[300px] truncate">{conversation.last_message || "No message"}</TableCell>
                            <TableCell>{conversation.message_count}</TableCell>
                            <TableCell>
                              <Badge variant={conversation.is_active ? "default" : "outline"}>
                                {conversation.is_active ? "Active" : "Closed"}
                              </Badge>
                            </TableCell>
                            <TableCell>{new Date(conversation.created_at).toLocaleDateString()}</TableCell>
                            <TableCell>{new Date(conversation.last_message_time).toLocaleDateString()}</TableCell>
                            <TableCell className="text-right">
                              <div className="flex justify-end gap-2">
                                <Button asChild variant="outline" size="sm" className="h-8">
                                  <Link
                                    href={`/chat?character=${conversation.character_id}&conversation=${conversation.id}`}
                                  >
                                    <MessageSquare className="mr-2 h-4 w-4" />
                                    Continue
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
                                      <Calendar className="mr-2 h-4 w-4" />
                                      <span>View History</span>
                                    </DropdownMenuItem>
                                    <DropdownMenuItem>
                                      {conversation.is_active ? (
                                        <>
                                          <span className="mr-2">🔒</span>
                                          <span>Close Conversation</span>
                                        </>
                                      ) : (
                                        <>
                                          <span className="mr-2">🔓</span>
                                          <span>Reopen Conversation</span>
                                        </>
                                      )}
                                    </DropdownMenuItem>
                                    <DropdownMenuSeparator />
                                    <DropdownMenuItem className="text-destructive">
                                      <Trash2 className="mr-2 h-4 w-4" />
                                      <span>Delete</span>
                                    </DropdownMenuItem>
                                  </DropdownMenuContent>
                                </DropdownMenu>
                              </div>
                            </TableCell>
                          </TableRow>
                        ))
                      )}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
