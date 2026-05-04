"use client"

import type React from "react"
import { useState, useRef, useEffect } from "react"
import { 
  Bot,
  Brain,
  Command,
  Globe,
  Menu,
  MessageSquare, 
  Plus, 
  Send, 
  User, 
  Zap,
  X,
  PenSquare,
  ChevronRight,
  Home,
  Settings,
  Trash2,
  Edit3,
  MoreHorizontal,
  Users,
  Target,
  BarChart3,
  Share2,
  Database,
  Clock,
  Sparkles,
  ArrowRight,
  Copy,
  ThumbsUp,
  ThumbsDown,
  RefreshCw,
  Loader2,
  Search,
  Filter,
  Star,
  Lightbulb,
  Activity,
  Wifi,
  WifiOff
} from "lucide-react"

import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Textarea } from "@/components/ui/textarea"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"
import { 
  DropdownMenu, 
  DropdownMenuContent, 
  DropdownMenuItem, 
  DropdownMenuSeparator, 
  DropdownMenuTrigger 
} from "@/components/ui/dropdown-menu"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Card, CardContent } from "@/components/ui/card"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { useWebSocket } from "@/contexts/websocket-context"
import { toast } from "sonner"
import { cn } from "@/lib/utils"
import { DashboardHeader } from "@/components/dashboard-header"

interface Character {
  id: string
  name: string
  personality: string | Record<string, any>
  avatar_url: string | null
  is_active: boolean
  last_interaction: string | null
}

interface Message {
  id: string
  sender_type: 'user' | 'character'
  sender_id: string
  content: string
  timestamp: string
  metadata?: any
  // Legacy support for role field
  role?: 'user' | 'assistant'
}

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

export default function ChatPage() {
  const [characters, setCharacters] = useState<Character[]>([])
  const [selectedCharacter, setSelectedCharacter] = useState<Character | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [selectedConversation, setSelectedConversation] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [charactersLoading, setCharactersLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(false) // Default kapalı, düz sayfa gibi
  const [suggestions, setSuggestions] = useState<string[]>([])
  const [showSuggestions, setShowSuggestions] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedFilter, setSelectedFilter] = useState<'all' | 'characters' | 'system'>('all')
  const [commandSuggestions, setCommandSuggestions] = useState<string[]>([]) // Input suggestions
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const { isAuthenticated } = useAuth()
  const { events, isConnected } = useWebSocket()

  const isSystemAI = selectedCharacter?.id === 'system-ai'

  // Generate simple starter suggestions
  useEffect(() => {
    if (isSystemAI) {
      const contextSuggestions = [
        'Create a new character',
        'Show all characters',
        'Connect social media',
        'View analytics'
      ]
      setSuggestions(contextSuggestions)
    } else if (selectedCharacter) {
      const characterSuggestions = [
        'Help me with a task',
        'Analyze this topic',
        'Create content',
        'Answer a question'
      ]
      setSuggestions(characterSuggestions)
    }
  }, [selectedCharacter, isSystemAI])

  // Command suggestions based on input
  useEffect(() => {
    if (inputValue.trim()) {
      const input = inputValue.toLowerCase()
      const allCommands = [
        'create a new character',
        'show all characters', 
        'connect twitter account',
        'connect instagram account',
        'set up automated posting',
        'view analytics dashboard',
        'show system status',
        'configure behavior settings',
        'add knowledge base',
        'start research mode',
        'pause all activities',
        'generate growth report'
      ]
      
      const filtered = allCommands.filter(cmd => 
        cmd.includes(input) || input.split(' ').some(word => cmd.includes(word))
      )
      setCommandSuggestions(filtered.slice(0, 3))
    } else {
      setCommandSuggestions([])
    }
  }, [inputValue])

  // Get unique characters for filter dropdown
  const uniqueCharacters = conversations.reduce((acc: Array<{id: string, name: string}>, conv) => {
    if (conv.character_id && conv.character_name && !acc.find(char => char.id === conv.character_id)) {
      acc.push({ id: conv.character_id, name: conv.character_name })
    }
    return acc
  }, [])

  const filteredConversations = conversations.filter(conv => {
    const matchesSearch = conv.character_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         (conv.last_message?.toLowerCase().includes(searchQuery.toLowerCase()))
    
    if (selectedFilter === 'system') return matchesSearch && conv.character_id === 'system-ai'
    if (selectedFilter === 'characters') return matchesSearch && conv.character_id !== 'system-ai'
    return matchesSearch
  })

  const systemPrompts = [
    { 
      id: '1', 
      name: 'Character Management', 
      icon: Users, 
      example: 'Create a new character named Alex with a friendly personality',
      priority: 'high',
      badge: 'Start Here',
      description: 'Create, edit, and manage AI characters'
    },
    { 
      id: '2', 
      name: 'Social Media', 
      icon: Share2, 
      example: 'Connect my Twitter account to start posting',
      priority: 'high',
      badge: 'Popular',
      description: 'Connect platforms and manage posting'
    },
    { 
      id: '3', 
      name: 'Behavior Setup', 
      icon: Target, 
      example: 'Set up auto-reply for mentions every 30 minutes',
      priority: 'medium',
      badge: null,
      description: 'Set up automation and tracking goals'
    },
    { 
      id: '4', 
      name: 'Knowledge Base', 
      icon: Database, 
      example: 'Add https://example.com to knowledge base',
      priority: 'medium',
      badge: null,
      description: 'Manage character knowledge and research'
    },
    { 
      id: '5', 
      name: 'Analytics', 
      icon: BarChart3, 
      example: 'Show me character performance this month',
      priority: 'low',
      badge: null,
      description: 'Track performance and growth'
    },
    { 
      id: '6', 
      name: 'Quick Actions', 
      icon: Zap, 
      example: 'Show system status and health',
      priority: 'low',
      badge: 'New',
      description: 'Common tasks and shortcuts'
    }
  ]

  // Load characters and conversations on mount
  useEffect(() => {
    const loadData = async () => {
      if (!isAuthenticated) {
        setCharactersLoading(false)
        return
      }

      try {
        // Load characters
        const charactersResponse = await api.getCharacters()
        if (charactersResponse.success && charactersResponse.data) {
          // Add System AI
          const systemAI: Character = {
            id: 'system-ai',
            name: 'System AI',
            personality: { type: 'system' },
            avatar_url: null,
            is_active: true,
            last_interaction: null
          }
          setCharacters([systemAI, ...charactersResponse.data])
          setSelectedCharacter(systemAI)
        }

        // Load all conversations using the same API as conversations page
        const conversationsResponse = await api.getAllConversations()
        if (conversationsResponse.success && conversationsResponse.data) {
          // Filter out conversations with invalid dates and sort by most recent
          const validConversations = conversationsResponse.data
            .filter((conv: any) => conv.last_message_time && conv.last_message_time !== 'Invalid Date')
            .sort((a: any, b: any) => {
              const dateA = new Date(a.last_message_time).getTime()
              const dateB = new Date(b.last_message_time).getTime()
              return dateB - dateA
            })
          setConversations(validConversations)
        }
      } catch (err) {
        console.error('Failed to load data:', err)
      } finally {
        setCharactersLoading(false)
      }
    }

    loadData()
  }, [isAuthenticated])

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const formatTime = (timestamp: string) => {
    try {
      if (!timestamp || timestamp === 'Invalid Date') return ''
      const date = new Date(timestamp)
      if (isNaN(date.getTime())) return ''
      
      const now = new Date()
      const isToday = date.toDateString() === now.toDateString()
      
      if (isToday) {
        return date.toLocaleTimeString([], { 
          hour: '2-digit', 
          minute: '2-digit' 
        })
      } else {
        return date.toLocaleDateString([], { 
          month: 'short', 
          day: 'numeric' 
        })
      }
    } catch {
      return ''
    }
  }

  const formatDate = (timestamp: string) => {
    try {
      if (!timestamp || timestamp === 'Invalid Date') return ''
      const date = new Date(timestamp)
      if (isNaN(date.getTime())) return ''
      
      return date.toLocaleDateString([], {
        month: 'long',
        day: 'numeric',
        year: 'numeric'
      })
    } catch {
      return ''
    }
  }

  const handleSendMessage = async () => {
    if (!inputValue.trim() || !selectedCharacter || isLoading) return

    const messageContent = inputValue
    setInputValue("")
    setIsLoading(true)
    
    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }

    // Add user message
    const userMessage: Message = {
      id: `user-${Date.now()}`,
      sender_type: "user",
      sender_id: "current-user",
      content: messageContent,
      timestamp: new Date().toISOString(),
      role: "user" // Legacy support
    }
    setMessages(prev => [...prev, userMessage])

    try {
      if (isSystemAI) {
        // Handle system AI locally
        setTimeout(() => {
          const response: Message = {
            id: `assistant-${Date.now()}`,
            sender_type: "character",
            sender_id: "system-ai",
            content: "I'm processing your request. This feature is being implemented.",
            timestamp: new Date().toISOString(),
            role: "assistant" // Legacy support
          }
          setMessages(prev => [...prev, response])
          setIsLoading(false)
        }, 1000)
      } else {
        const response = await api.sendMessage(selectedCharacter.id, messageContent)
        if (response.success && response.data) {
          const assistantMessage: Message = {
            id: `assistant-${Date.now()}`,
            sender_type: "character",
            sender_id: selectedCharacter.id,
            content: response.data.message || "Message received",
            timestamp: new Date().toISOString(),
            role: "assistant" // Legacy support
          }
          setMessages(prev => [...prev, assistantMessage])
        }
      }
    } catch (err) {
      toast.error('Failed to send message')
      setMessages(prev => prev.filter(msg => msg.id !== userMessage.id))
    } finally {
      setIsLoading(false)
    }
  }

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current
    if (textarea) {
      textarea.style.height = 'auto'
      textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px'
    }
  }, [inputValue])

  const handleNewChat = () => {
    setSelectedConversation(null)
    setMessages([])
    setSelectedCharacter(characters.find(c => c.id === 'system-ai') || null)
  }

  const loadConversation = async (conversationId: string) => {
    try {
      setIsLoading(true)
      
      // Find the conversation to get character info
      const conversation = conversations.find(c => c.id === conversationId)
      if (!conversation) {
        toast.error('Conversation not found')
        setIsLoading(false)
        return
      }

      // Set the character for this conversation
      const char = characters.find(c => c.id === conversation.character_id)
      if (char) {
        setSelectedCharacter(char)
      }

      // Load conversation messages
      const response = await api.getConversation(conversationId)
      if (response.success && response.data) {
        setMessages(response.data.messages || [])
        setSelectedConversation(conversationId)
      } else {
        toast.error('Failed to load conversation messages')
      }
    } catch (err) {
      toast.error('Failed to load conversation')
      console.error('Load conversation error:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const ConversationsList = () => (
    <div className="flex flex-col h-full">
      {/* Search and Filter */}
      <div className="pl-3 pr-0 py-3 space-y-3 border-b border-border/50">
        <div className="relative mr-3">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-3 w-3 text-muted-foreground" />
          <Input
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8 h-8 text-xs bg-muted/30 border-0 focus-visible:ring-1"
          />
        </div>
        
        <div className="flex gap-1 mr-3">
          <Button
            variant={selectedFilter === 'all' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('all')}
            className="flex-1 h-6 text-xs"
          >
            All
          </Button>
          <Button
            variant={selectedFilter === 'system' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('system')}
            className="flex-1 h-6 text-xs"
          >
            System
          </Button>
          <Button
            variant={selectedFilter === 'characters' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('characters')}
            className="flex-1 h-6 text-xs"
          >
            Characters
          </Button>
        </div>
      </div>

      {/* Conversations List */}
      <ScrollArea className="flex-1">
        <div className="p-2 space-y-1">
          {/* Current conversation indicator */}
          {messages.length > 0 && !selectedConversation && (
            <div className="mb-2">
              <div className="w-full flex items-center gap-2 p-2 rounded-lg bg-primary/5 border border-primary/20">
                <Avatar className="h-6 w-6">
                  {isSystemAI ? (
                    <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground text-xs">
                      <Command className="h-2.5 w-2.5" />
                    </AvatarFallback>
                  ) : (
                    <AvatarImage
                      src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`}
                      alt={selectedCharacter?.name}
                    />
                  )}
                </Avatar>
                <div className="flex-1 text-left min-w-0">
                  <p className="text-xs font-medium truncate">{selectedCharacter?.name}</p>
                  <p className="text-xs text-muted-foreground">Active conversation</p>
                </div>
              </div>
            </div>
          )}

          {/* Characters Section */}
          {selectedFilter === 'characters' && characters.filter(char => char.id !== 'system-ai' && char.is_active).length > 0 && (
            <div className="mb-3">
              <h4 className="text-xs font-medium text-muted-foreground pl-2 pr-0 py-1">Start New Chat</h4>
              <div className="space-y-1">
                {characters
                  .filter(char => char.id !== 'system-ai' && char.is_active)
                  .map((char) => (
                    <button
                      key={char.id}
                      className="w-full flex items-center gap-2 pl-2 pr-0 py-2 rounded-lg hover:bg-muted/30 transition-colors"
                      onClick={() => {
                        setSelectedCharacter(char)
                        setMessages([])
                        setSelectedConversation(null)
                        setSidebarOpen(false)
                      }}
                    >
                      <Avatar className="h-6 w-6">
                        <AvatarImage
                          src={char.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${char.name}`}
                          alt={char.name}
                        />
                      </Avatar>
                      <div className="flex-1 text-left min-w-0">
                        <p className="text-xs font-medium truncate">{char.name}</p>
                        <p className="text-xs text-muted-foreground">Start conversation</p>
                      </div>
                    </button>
                  ))}
              </div>
            </div>
          )}

          {/* Saved conversations */}
          {filteredConversations.length > 0 && (
            <div>
              <h4 className="text-xs font-medium text-muted-foreground pl-2 pr-0 py-1">Recent Conversations</h4>
              <div className="space-y-1">
                {filteredConversations.map((conv) => (
                  <button
                    key={conv.id}
                    className={`w-full flex items-center gap-2 pl-2 pr-0 py-2 rounded-lg hover:bg-muted/30 transition-colors group ${
                      selectedConversation === conv.id ? 'bg-muted/50' : ''
                    }`}
                    onClick={() => loadConversation(conv.id)}
                  >
                    <Avatar className="h-6 w-6">
                      {conv.character_id === 'system-ai' ? (
                        <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground text-xs">
                          <Command className="h-2.5 w-2.5" />
                        </AvatarFallback>
                      ) : (
                        <AvatarImage
                          src={`https://api.dicebear.com/7.x/personas/svg?seed=${conv.character_name}`}
                          alt={conv.character_name}
                        />
                      )}
                    </Avatar>
                    <div className="flex-1 text-left min-w-0">
                      <div className="flex items-center gap-1 mb-0.5">
                        <p className="text-xs font-medium truncate">{conv.character_name}</p>
                        {conv.character_id === 'system-ai' && (
                          <Badge variant="secondary" className="h-3 px-1 text-xs scale-75">AI</Badge>
                        )}
                        <Badge variant={conv.is_active ? "default" : "outline"} className="h-3 px-1 text-xs scale-75">
                          {conv.is_active ? "Active" : "Closed"}
                        </Badge>
                      </div>
                      {conv.last_message && (
                        <p className="text-xs text-muted-foreground/80 truncate mb-0.5">
                          {conv.last_message.length > 45 ? conv.last_message.substring(0, 45) + '...' : conv.last_message}
                        </p>
                      )}
                      <p className="text-xs text-muted-foreground/60">
                        {conv.message_count} messages • {formatTime(conv.last_message_time)}
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {filteredConversations.length === 0 && !messages.length && (
            <div className="text-center py-8">
              <MessageSquare className="h-6 w-6 mx-auto text-muted-foreground/50 mb-2" />
              <p className="text-xs text-muted-foreground">No conversations yet</p>
              <p className="text-xs text-muted-foreground/60 mt-1">Start chatting to see history</p>
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  )

  return (
    <div className="flex h-screen bg-background">
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <DashboardHeader 
          breadcrumbs={[
            { title: "AI Interface" }
          ]}
          hideThemeToggle={true}
        >
          <div className="flex items-center gap-2">
            {/* Chat Toggle - Sidebar indicator */}
            <button 
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className={`flex items-center gap-1 px-2 py-1 rounded-md transition-all duration-200 hover:bg-muted/50 ${
                sidebarOpen ? 'bg-muted text-foreground' : ''
              }`}
              title={sidebarOpen ? "Close Chat History" : "Open Chat History"}
            >
              <ChevronRight className={`h-3 w-3 transition-transform duration-200 ${
                sidebarOpen ? 'rotate-180 text-primary' : 'text-muted-foreground'
              }`} />
              {conversations.length > 0 && !sidebarOpen && (
                <div className="h-1.5 w-1.5 bg-red-500 rounded-full animate-pulse" />
              )}
            </button>
            
            <Badge variant={isConnected ? "outline" : "destructive"} className="text-xs h-6 px-2">
              <div className={`h-2 w-2 rounded-full mr-1.5 ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
              {isConnected ? 'Connected' : 'Offline'}
            </Badge>
            
            <Button 
              variant="ghost"
              size="icon"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className={`relative h-7 w-7 transition-all duration-200 ${
                sidebarOpen ? 'bg-muted text-primary' : 'hover:bg-muted/50'
              }`}
              title="Chat History"
            >
              <MessageSquare className="h-4 w-4" />
              {conversations.length > 0 && !sidebarOpen && (
                <div className="absolute -top-0.5 -right-0.5 h-1.5 w-1.5 bg-red-500 rounded-full animate-pulse" />
              )}
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon">
                  <MoreHorizontal className="h-5 w-5" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem onClick={handleNewChat}>
                  <Plus className="h-4 w-4 mr-2" />
                  New Chat
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {characters.map((char) => (
                  <DropdownMenuItem
                    key={char.id}
                    onClick={() => {
                      setSelectedCharacter(char)
                      setMessages([])
                      setSelectedConversation(null)
                    }}
                  >
                    <Bot className="h-4 w-4 mr-2" />
                    {char.name}
                    {selectedCharacter?.id === char.id && (
                      <div className="ml-auto h-2 w-2 bg-primary rounded-full" />
                    )}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </DashboardHeader>

        {/* Messages */}
        <ScrollArea className="flex-1">
          <div className="max-w-4xl mx-auto px-4">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center min-h-[calc(100vh-12rem)] p-6 text-center">
                {/* Character Avatar and Info */}
                <div className="mb-8 space-y-4">
                  <Avatar className="h-16 w-16 mx-auto">
                    {isSystemAI ? (
                      <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground">
                        <Command className="h-8 w-8" />
                      </AvatarFallback>
                    ) : (
                      <AvatarImage
                        src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`}
                        alt={selectedCharacter?.name}
                      />
                    )}
                  </Avatar>
                  <div className="space-y-2">
                    <h1 className="text-2xl font-bold">
                      {isSystemAI ? 'System AI' : selectedCharacter?.name || 'AI Assistant'}
                    </h1>
                    <p className="text-muted-foreground text-sm max-w-md mx-auto leading-relaxed">
                      {isSystemAI 
                        ? 'Your intelligent assistant for managing AI characters, automating tasks, and controlling your entire system.'
                        : `Chat with ${selectedCharacter?.name}. How can I help you today?`
                      }
                    </p>
                  </div>
                  {selectedCharacter?.is_active && (
                    <Badge variant="outline" className="bg-green-50 border-green-200 text-green-700">
                      <div className="h-2 w-2 bg-green-500 rounded-full mr-2" />
                      Online
                    </Badge>
                  )}
                </div>

                {/* Quick Actions for System AI */}
                {isSystemAI && (
                  <div className="w-full max-w-4xl mb-6">
                    <div className="grid grid-cols-3 gap-4">
                      {systemPrompts.slice(0, 6).map((prompt) => (
                        <button
                          key={prompt.id}
                          onClick={() => setInputValue(prompt.example)}
                          className="group relative p-3 rounded-lg border border-border/40 hover:border-border bg-background/50 hover:bg-background/80 transition-all duration-200 text-center min-h-[100px]"
                        >
                          <div className="flex flex-col items-center justify-center h-full space-y-2">
                            <div className="h-6 w-6 rounded-md bg-primary/10 group-hover:bg-primary/20 flex items-center justify-center transition-colors">
                              <prompt.icon className="h-3 w-3 text-primary" />
                            </div>
                            <div className="space-y-1">
                              <div className="flex items-center justify-center gap-1 flex-wrap">
                                <span className="text-xs font-medium leading-tight">{prompt.name}</span>
                                {prompt.badge && (
                                  <Badge variant="secondary" className="text-xs h-3 px-1 scale-90">
                                    {prompt.badge}
                                  </Badge>
                                )}
                              </div>
                              <p className="text-xs text-muted-foreground leading-tight line-clamp-2">
                                {prompt.description}
                              </p>
                            </div>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Starter Suggestions */}
                {suggestions.length > 0 && (
                  <div className="flex flex-wrap justify-center gap-2 max-w-2xl">
                    {suggestions.map((suggestion, index) => (
                      <button
                        key={index}
                        onClick={() => setInputValue(suggestion)}
                        className="px-3 py-1.5 bg-muted/60 hover:bg-muted rounded-full text-xs font-medium transition-colors"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-4 py-4">
                {messages.map((message, index) => {
                  // Determine if this is a user message using sender_type or fallback to role
                  const isUserMessage = message.sender_type === 'user' || message.role === 'user'
                  
                  return (
                    <div key={message.id} className={`flex gap-4 max-w-none ${
                      isUserMessage ? 'justify-end' : 'justify-start'
                    }`}>
                      {!isUserMessage && (
                        <Avatar className="h-9 w-9 mt-1 ring-2 ring-background shadow-md">
                          {isSystemAI ? (
                            <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground">
                              <Command className="h-4 w-4" />
                            </AvatarFallback>
                          ) : (
                            <AvatarImage
                              src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`}
                              alt={selectedCharacter?.name}
                            />
                          )}
                        </Avatar>
                      )}
                      <div className={`group max-w-[85%] ${
                        isUserMessage ? 'flex flex-col items-end' : 'flex flex-col items-start'
                      }`}>
                        {/* Message header with name and time */}
                        <div className={`flex items-center gap-2 mb-1 ${
                          isUserMessage ? 'flex-row-reverse' : 'flex-row'
                        }`}>
                          <span className="text-xs text-muted-foreground font-medium">
                            {isUserMessage ? 'You' : (isSystemAI ? 'System AI' : selectedCharacter?.name)}
                          </span>
                          <span className="text-xs text-muted-foreground/70">
                            {new Date(message.timestamp).toLocaleTimeString([], { 
                              hour: '2-digit', 
                              minute: '2-digit' 
                            })}
                          </span>
                        </div>
                        
                        {/* Message content */}
                        <div className={`relative rounded-2xl p-3 shadow-sm ${
                          isUserMessage 
                            ? 'bg-primary text-primary-foreground ml-4' 
                            : 'bg-muted/50 border mr-4'
                        }`}>
                          <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>
                          
                          {/* Message actions */}
                          <div className={`opacity-0 group-hover:opacity-100 transition-opacity absolute -bottom-8 ${
                            isUserMessage ? 'left-0' : 'right-0'
                          } flex items-center gap-1`}>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-6 w-6 text-muted-foreground hover:text-foreground"
                              onClick={() => navigator.clipboard.writeText(message.content)}
                            >
                              <Copy className="h-3 w-3" />
                            </Button>
                            {!isUserMessage && (
                              <>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-6 w-6 text-muted-foreground hover:text-foreground"
                                >
                                  <ThumbsUp className="h-3 w-3" />
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-6 w-6 text-muted-foreground hover:text-foreground"
                                >
                                  <ThumbsDown className="h-3 w-3" />
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-6 w-6 text-muted-foreground hover:text-foreground"
                                >
                                  <RefreshCw className="h-3 w-3" />
                                </Button>
                              </>
                            )}
                          </div>
                        </div>
                      </div>
                      {isUserMessage && (
                        <Avatar className="h-9 w-9 mt-1 ring-2 ring-background shadow-md">
                          <AvatarFallback className="bg-gradient-to-br from-muted to-muted/80">
                            <User className="h-4 w-4" />
                          </AvatarFallback>
                        </Avatar>
                      )}
                    </div>
                  )
                })}
                
                {isLoading && (
                  <div className="flex gap-4 justify-start">
                    <Avatar className="h-9 w-9 mt-1 ring-2 ring-background shadow-md">
                      {isSystemAI ? (
                        <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground">
                          <Command className="h-4 w-4" />
                        </AvatarFallback>
                      ) : (
                        <AvatarImage
                          src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`}
                          alt={selectedCharacter?.name}
                        />
                      )}
                    </Avatar>
                    <div className="flex flex-col items-start max-w-[85%]">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs text-muted-foreground font-medium">
                          {isSystemAI ? 'System AI' : selectedCharacter?.name}
                        </span>
                        <span className="text-xs text-muted-foreground/70">
                          {new Date().toLocaleTimeString([], { 
                            hour: '2-digit', 
                            minute: '2-digit' 
                          })}
                        </span>
                      </div>
                      <div className="bg-muted/50 border rounded-2xl p-3 mr-4">
                        <div className="flex items-center gap-2">
                          <div className="flex gap-1">
                            <div className="h-2 w-2 bg-primary/60 rounded-full animate-bounce" />
                            <div className="h-2 w-2 bg-primary/60 rounded-full animate-bounce delay-100" />
                            <div className="h-2 w-2 bg-primary/60 rounded-full animate-bounce delay-200" />
                          </div>
                          <span className="text-xs text-muted-foreground">Thinking...</span>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        </ScrollArea>

        {/* Input Area */}
        <div className="border-t bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="max-w-4xl mx-auto p-4">
            {/* Command Suggestions - appear above input when typing */}
            {commandSuggestions.length > 0 && (
              <div className="absolute bottom-full left-4 right-4 mb-2 bg-background border rounded-xl shadow-lg p-2 space-y-1 max-w-4xl mx-auto">
                <div className="text-xs text-muted-foreground px-2 py-1 font-medium">Suggestions</div>
                {commandSuggestions.map((suggestion, index) => (
                  <button
                    key={index}
                    className="w-full text-left px-3 py-2 text-sm hover:bg-muted rounded-lg transition-colors flex items-center gap-2"
                    onClick={() => {
                      setInputValue(suggestion)
                      setCommandSuggestions([])
                    }}
                  >
                    <Lightbulb className="h-3 w-3 text-primary" />
                    {suggestion}
                  </button>
                ))}
              </div>
            )}
            
            {/* Character Status & Input */}
            <div className="space-y-3">
              {/* Character info bar */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Avatar className="h-7 w-7">
                    {isSystemAI ? (
                      <AvatarFallback className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground text-xs">
                        <Command className="h-3 w-3" />
                      </AvatarFallback>
                    ) : (
                      <AvatarImage
                        src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`}
                        alt={selectedCharacter?.name}
                      />
                    )}
                  </Avatar>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium">
                      {isSystemAI ? 'System AI' : selectedCharacter?.name || 'AI Assistant'}
                    </span>
                    {selectedCharacter?.is_active && (
                      <div className="flex items-center gap-1">
                        <div className="h-2 w-2 bg-green-400 rounded-full" />
                        <span className="text-xs text-muted-foreground">Online</span>
                      </div>
                    )}
                  </div>
                </div>
                
                {/* Quick actions */}
                <div className="flex items-center gap-1">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-7 px-2 text-xs"
                    onClick={() => {
                      setMessages([])
                      setSelectedConversation(null)
                    }}
                  >
                    <RefreshCw className="h-3 w-3 mr-1" />
                    Clear
                  </Button>
                  <Badge variant={isConnected ? "outline" : "destructive"} className="text-xs h-5 px-2">
                    <div className={`h-1.5 w-1.5 rounded-full mr-1.5 ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
                    {isConnected ? 'Connected' : 'Disconnected'}
                  </Badge>
                </div>
              </div>
              
              {/* Input field */}
              <div className="relative">
                <div className="flex items-end gap-2 bg-muted/30 rounded-2xl border border-muted p-2">
                  <Textarea
                    ref={textareaRef}
                    placeholder={`Message ${selectedCharacter?.name || 'AI'}...`}
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault()
                        handleSendMessage()
                      }
                      if (e.key === 'Escape') {
                        setCommandSuggestions([])
                      }
                    }}
                    className="flex-1 resize-none min-h-[40px] max-h-[160px] border-0 bg-transparent focus-visible:ring-0 focus-visible:ring-offset-0 placeholder:text-muted-foreground/60"
                    rows={1}
                  />
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-muted-foreground hover:text-foreground"
                      disabled={isLoading}
                    >
                      <Activity className="h-4 w-4" />
                    </Button>
                    <Button 
                      onClick={handleSendMessage}
                      disabled={!inputValue.trim() || isLoading}
                      size="icon"
                      className="h-8 w-8 rounded-xl"
                    >
                      {isLoading ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Send className="h-4 w-4" />
                      )}
                    </Button>
                  </div>
                </div>
              </div>
              
              {/* Footer info */}
              <div className="flex items-center justify-between text-xs text-muted-foreground">
                <span>Press Enter to send, Shift + Enter for new line</span>
                <span>{inputValue.length}/2000</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Right Sidebar - Chat History */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 lg:relative lg:inset-auto lg:w-[350px]">
          <div className="absolute inset-0 bg-black/50 lg:hidden" onClick={() => setSidebarOpen(false)} />
          <div className="absolute right-0 lg:relative w-[350px] sm:w-[300px] h-full bg-background/95 backdrop-blur border-l border-border/50 flex flex-col">
            <div className="h-14 flex items-center justify-between px-3 border-b border-border/50">
              <div className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4 text-primary" />
                <h3 className="font-medium text-sm">Conversation History</h3>
                <Badge variant="outline" className="h-4 px-1.5 text-xs">
                  {conversations.length}
                </Badge>
              </div>
              <Button 
                size="sm" 
                variant="ghost" 
                className="h-7 px-2 hover:bg-muted/50 text-xs"
                onClick={() => setSidebarOpen(false)}
              >
                <X className="h-3 w-3 mr-1" />
                Close
              </Button>
            </div>
            <ConversationsList />
          </div>
        </div>
      )}
    </div>
  )
}