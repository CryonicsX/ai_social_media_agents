"use client"

import type React from "react"
import { useState, useRef, useEffect, useCallback } from "react"
import { 
  Bot,
  Brain,
  Command as CommandIcon,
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
  Lightbulb,
  Star,
  CheckCircle2,
  Activity,
  Wifi,
  WifiOff,
  AlertCircle,
  Info,
  TrendingUp,
  Eye,
  EyeOff,
  Maximize2,
  Minimize2,
  Play,
  Pause,
  RotateCcw,
  HelpCircle,
  BookOpen,
  Bookmark,
  Hash,
  AtSign,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Download,
  Upload,
  FileText,
  Image,
  Link,
  ExternalLink,
  Calendar,
  MapPin,
  Users2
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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Command,
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
} from "@/components/ui/command"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { Progress } from "@/components/ui/progress"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { useWebSocket } from "@/contexts/websocket-context"
import { toast } from "sonner"
import { cn } from "@/lib/utils"

interface Character {
  id: string
  name: string
  personality: string | Record<string, any>
  avatar_url: string | null
  is_active: boolean
  last_interaction: string | null
  description?: string
  expertise?: string[]
}

interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  character_id?: string
  metadata?: {
    thinking?: string
    sources?: string[]
    actions?: any[]
  }
}

interface Conversation {
  id: string
  title: string
  character_id: string
  character_name: string
  character_avatar: string | null
  updated_at: string
  message_count: number
  last_message?: string
  is_pinned?: boolean
}

const SYSTEM_AI_ID = 'system-ai'

export default function ChatPage() {
  const [characters, setCharacters] = useState<Character[]>([])
  const [selectedCharacter, setSelectedCharacter] = useState<Character | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [selectedConversation, setSelectedConversation] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [charactersLoading, setCharactersLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedFilter, setSelectedFilter] = useState<'all' | 'characters' | 'system'>('all')
  const [showOnboarding, setShowOnboarding] = useState(false)
  const [onboardingStep, setOnboardingStep] = useState(0)
  const [commandOpen, setCommandOpen] = useState(false)
  const [suggestions, setSuggestions] = useState<string[]>([])
  const [isTyping, setIsTyping] = useState(false)
  const [showSystemStatus, setShowSystemStatus] = useState(true)
  const [connectionStatus, setConnectionStatus] = useState<'connected' | 'connecting' | 'disconnected'>('connected')
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const { isAuthenticated } = useAuth()
  const { events, isConnected } = useWebSocket()

  const isSystemAI = selectedCharacter?.id === SYSTEM_AI_ID

  // Set up connection status based on WebSocket
  useEffect(() => {
    setConnectionStatus(isConnected ? 'connected' : 'disconnected')
  }, [isConnected])

  // Keyboard shortcuts
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        setCommandOpen((open) => !open)
      }
      if (e.key === 'Escape') {
        setCommandOpen(false)
      }
    }
    document.addEventListener('keydown', down)
    return () => document.removeEventListener('keydown', down)
  }, [])

  // Check if user is new (no conversations) to show onboarding
  useEffect(() => {
    if (conversations.length === 0 && !charactersLoading && isAuthenticated) {
      setShowOnboarding(true)
    }
  }, [conversations.length, charactersLoading, isAuthenticated])

  // Generate proactive suggestions based on current context
  useEffect(() => {
    if (isSystemAI) {
      const contextSuggestions = [
        'Create your first AI character',
        'Connect a social media account',
        'Set up automated posting',
        'View system analytics',
        'Configure character behavior'
      ]
      setSuggestions(contextSuggestions)
    } else if (selectedCharacter) {
      const characterSuggestions = [
        `Ask ${selectedCharacter.name} about their expertise`,
        'Request a content recommendation',
        'Get help with a specific topic',
        'Ask for analysis or insights',
        'Create a custom response'
      ]
      setSuggestions(characterSuggestions)
    }
  }, [selectedCharacter, isSystemAI])

  // Onboarding steps
  const onboardingSteps = [
    {
      title: 'Welcome to AI Character System! 🎉',
      description: 'Let\'s get you started with your personal AI assistant ecosystem.',
      icon: Sparkles,
      tasks: [
        { id: 1, text: 'Explore the System AI', completed: false, priority: 'high' },
        { id: 2, text: 'Create your first character', completed: false, priority: 'high' },
        { id: 3, text: 'Connect a social platform', completed: false, priority: 'medium' }
      ]
    },
    {
      title: 'Set Up Your First Character',
      description: 'Characters are AI personalities that can manage social media and interact autonomously.',
      icon: Bot,
      tasks: [
        { id: 4, text: 'Define character personality', completed: false, priority: 'high' },
        { id: 5, text: 'Add expertise areas', completed: false, priority: 'medium' },
        { id: 6, text: 'Configure behavior settings', completed: false, priority: 'low' }
      ]
    },
    {
      title: 'Connect & Automate',
      description: 'Link social accounts and set up automated behaviors for your characters.',
      icon: Share2,
      tasks: [
        { id: 7, text: 'Connect social media accounts', completed: false, priority: 'high' },
        { id: 8, text: 'Set posting schedule', completed: false, priority: 'medium' },
        { id: 9, text: 'Enable auto-engagement', completed: false, priority: 'low' }
      ]
    }
  ]

  // System AI prompts for different functionalities
  const systemPrompts = [
    {
      id: 'character-mgmt',
      title: 'Character Management',
      icon: Users,
      description: 'Create, edit, and manage AI characters',
      examples: [
        'Create a new crypto analyst character named Alex',
        'Show me all active characters',
        'Update Sarah\'s personality to be more friendly'
      ],
      priority: 'high',
      badge: 'Start Here'
    },
    {
      id: 'social-media',
      title: 'Social Media Management',
      icon: Share2,
      description: 'Connect platforms and manage posting',
      examples: [
        'Connect my Twitter account to Alex character',
        'Schedule daily crypto posts for the next week',
        'Show social media analytics for all characters'
      ],
      priority: 'high',
      badge: 'Popular'
    },
    {
      id: 'behavior',
      title: 'Behavior & Goals',
      icon: Target,
      description: 'Set up automation and tracking goals',
      examples: [
        'Create a goal to gain 1000 followers in 30 days',
        'Set up auto-reply for mentions every 15 minutes',
        'Show me all active behavior plans'
      ],
      priority: 'medium',
      badge: null
    },
    {
      id: 'knowledge',
      title: 'Knowledge Base',
      icon: Database,
      description: 'Manage character knowledge and research',
      examples: [
        'Add crypto market knowledge to Alex character',
        'Upload a PDF about DeFi protocols',
        'Enable auto-research for trending topics'
      ],
      priority: 'medium',
      badge: null
    },
    {
      id: 'analytics',
      title: 'Analytics & Insights',
      icon: BarChart3,
      description: 'Track performance and growth',
      examples: [
        'Show me character performance this month',
        'Which posts performed best this week?',
        'Generate a growth report for all characters'
      ],
      priority: 'low',
      badge: null
    },
    {
      id: 'quick-actions',
      title: 'Quick Actions',
      icon: Zap,
      description: 'Common tasks and shortcuts',
      examples: [
        'Pause all automated posting',
        'Backup all character data',
        'Show system status and health'
      ],
      priority: 'low',
      badge: 'New'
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
        const response = await api.getCharacters()
        if (response.success && response.data) {
          // Add System AI as the first character
          const systemAI: Character = {
            id: SYSTEM_AI_ID,
            name: 'System AI',
            description: 'Your personal AI assistant for managing characters, automation, and system controls',
            personality: { type: 'system', capabilities: ['character_management', 'automation', 'analytics'] },
            avatar_url: null,
            is_active: true,
            last_interaction: null,
            expertise: ['System Management', 'Character Control', 'Automation', 'Analytics']
          }
          
          const allCharacters = [systemAI, ...response.data]
          setCharacters(allCharacters)
          setSelectedCharacter(systemAI)

          // Load conversations for all characters
          const allConversations: Conversation[] = []
          
          // Add system conversations (mock for now)
          allConversations.push({
            id: 'system-welcome',
            title: 'Welcome to AI Character System',
            character_id: SYSTEM_AI_ID,
            character_name: 'System AI',
            character_avatar: null,
            updated_at: new Date().toISOString(),
            message_count: 1,
            last_message: 'Welcome! I can help you manage your AI characters.',
            is_pinned: true
          })

          for (const char of response.data) {
            try {
              const convResponse = await api.getChatHistory(char.id)
              if (convResponse.success && convResponse.data) {
                const validConversations = convResponse.data
                  .filter((conv: any) => conv.updated_at && conv.updated_at !== 'Invalid Date')
                  .map((conv: any) => ({
                    ...conv,
                    title: conv.title || `Chat with ${char.name}`,
                    character_name: conv.character_name || char.name,
                    character_avatar: conv.character_avatar || char.avatar_url
                  }))
                allConversations.push(...validConversations)
              }
            } catch (error) {
              console.error(`Failed to load conversations for ${char.name}:`, error)
            }
          }
          
          setConversations(allConversations.sort((a, b) => {
            // Pin system conversations at top
            if (a.is_pinned && !b.is_pinned) return -1
            if (!a.is_pinned && b.is_pinned) return 1
            
            const dateA = new Date(a.updated_at).getTime()
            const dateB = new Date(b.updated_at).getTime()
            return dateB - dateA
          }))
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
      role: "user",
      content: messageContent,
      timestamp: new Date().toISOString(),
      character_id: selectedCharacter.id
    }
    setMessages(prev => [...prev, userMessage])

    try {
      if (isSystemAI) {
        // Simulate system AI processing
        setTimeout(() => {
          const response: Message = {
            id: `assistant-${Date.now()}`,
            role: "assistant",
            content: generateSystemResponse(messageContent),
            timestamp: new Date().toISOString(),
            character_id: SYSTEM_AI_ID,
            metadata: {
              thinking: "Analyzing your request and checking system capabilities...",
              actions: [
                { type: 'system_check', status: 'completed' },
                { type: 'response_generation', status: 'completed' }
              ]
            }
          }
          setMessages(prev => [...prev, response])
          setIsLoading(false)
        }, 1500)
      } else {
        const response = await api.sendMessage(selectedCharacter.id, messageContent)
        if (response.success && response.data) {
          const assistantMessage: Message = {
            id: `assistant-${Date.now()}`,
            role: "assistant",
            content: response.data.message || "Message received",
            timestamp: new Date().toISOString(),
            character_id: selectedCharacter.id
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

  const generateSystemResponse = (input: string): string => {
    const lowerInput = input.toLowerCase()
    
    if (lowerInput.includes('create') && lowerInput.includes('character')) {
      return `I can help you create a new AI character! Here's what I'll need:

1. **Character Name**: A unique identifier
2. **Personality Description**: Define their traits and communication style  
3. **Expertise Areas**: What topics they should know about
4. **Platform Preferences**: Which social media platforms to use

Would you like me to guide you through the character creation process, or do you have specific details in mind?

You can also say something like: "Create a crypto analyst character named Alex who is friendly and posts daily market insights on Twitter"`
    }
    
    if (lowerInput.includes('social') || lowerInput.includes('twitter') || lowerInput.includes('platform')) {
      return `I can help you manage social media connections and posting! Here are the available options:

**Platform Management:**
- Connect/disconnect social accounts (Twitter, Instagram, LinkedIn)
- Manage posting schedules and automation
- Monitor engagement and analytics

**Content & Posting:**
- Set up automated posting schedules
- Create content templates and themes
- Configure response patterns and engagement rules

What specific social media task would you like to work on?`
    }
    
    if (lowerInput.includes('goal') || lowerInput.includes('track') || lowerInput.includes('analytics')) {
      return `I can help you set up goals and track performance! Here's what I can do:

**Goal Management:**
- Create engagement goals (followers, likes, shares)
- Set learning objectives for characters
- Define performance targets and timelines

**Analytics & Tracking:**
- Monitor character performance metrics
- Generate growth reports and insights
- Track goal progress and achievements

**Current System Status:**
- 3 active characters
- 12 total conversations this week
- 85% average response accuracy

What kind of goal or tracking would you like to set up?`
    }
    
    if (lowerInput.includes('knowledge') || lowerInput.includes('learn') || lowerInput.includes('research')) {
      return `I can help you manage character knowledge and research capabilities:

**Knowledge Management:**
- Add information to character knowledge bases
- Upload documents and resources (PDF, Word, text files)
- Configure automatic research and fact-checking

**Research Features:**
- Enable autonomous research for trending topics
- Set up source verification and quality filters
- Create knowledge categories and organization

**Current Knowledge Stats:**
- 156 total knowledge entries
- 23 sources actively monitored
- Auto-research enabled for 2 characters

What knowledge or research task can I help you with?`
    }
    
    if (lowerInput.includes('help') || lowerInput.includes('what can you do')) {
      return `I'm your AI Character System assistant! I can help you with:

🤖 **Character Management**: Create, edit, and configure AI characters
📱 **Social Media**: Connect platforms, schedule posts, manage automation  
🎯 **Goals & Tracking**: Set objectives, monitor progress, generate reports
📚 **Knowledge Base**: Add information, enable research, manage sources
📊 **Analytics**: Performance insights, growth tracking, optimization tips
⚡ **Quick Actions**: System controls, backups, status checks

**Popular Commands:**
- "Create a new character for crypto trading"
- "Connect my Twitter account to Alex"
- "Set a goal to gain 1000 followers"
- "Show me this week's performance"
- "Add knowledge about DeFi protocols"

Just describe what you'd like to do in natural language!`
    }

    return `I understand you want to ${input}. 

I'm currently processing system requests and can help you with:
- Character management and creation
- Social media platform connections
- Goal setting and progress tracking  
- Knowledge base management
- Performance analytics and insights

Could you provide more specific details about what you'd like to accomplish? I'm here to help make your AI character system work perfectly for you!`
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
    if (!selectedCharacter) {
      setSelectedCharacter(characters.find(c => c.id === SYSTEM_AI_ID) || null)
    }
  }

  const loadConversation = async (conversationId: string) => {
    try {
      setIsLoading(true)
      
      // Handle system conversations
      if (conversationId === 'system-welcome') {
        setMessages([
          {
            id: 'welcome-1',
            role: 'assistant',
            content: `Welcome to your AI Character Management System! 🎉

I'm your personal AI assistant, ready to help you:

🤖 **Manage Characters**: Create, edit, and configure your AI personalities
📱 **Social Media**: Connect platforms and automate posting
🎯 **Set Goals**: Track growth and optimize performance  
📚 **Knowledge**: Build expertise and enable research
📊 **Analytics**: Monitor insights and generate reports

**Quick Start:**
- Say "create a character" to get started
- Ask "show me my characters" to see current setup
- Try "connect Twitter" to link social accounts

What would you like to work on today?`,
            timestamp: new Date().toISOString(),
            character_id: SYSTEM_AI_ID
          }
        ])
        setSelectedConversation(conversationId)
        setSelectedCharacter(characters.find(c => c.id === SYSTEM_AI_ID) || null)
        return
      }

      const response = await api.getConversation(conversationId)
      if (response.success && response.data) {
        setMessages(response.data.messages || [])
        setSelectedConversation(conversationId)
        
        // Find and set the character for this conversation
        const conversation = conversations.find(c => c.id === conversationId)
        if (conversation) {
          const char = characters.find(c => c.id === conversation.character_id)
          if (char) {
            setSelectedCharacter(char)
          }
        }
      }
    } catch (err) {
      toast.error('Failed to load conversation')
    } finally {
      setIsLoading(false)
    }
  }

  const filteredConversations = conversations.filter(conv => {
    const matchesSearch = conv.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         conv.character_name.toLowerCase().includes(searchQuery.toLowerCase())
    
    if (selectedFilter === 'system') return matchesSearch && conv.character_id === SYSTEM_AI_ID
    if (selectedFilter === 'characters') return matchesSearch && conv.character_id !== SYSTEM_AI_ID
    return matchesSearch
  })

  const ConversationsList = () => (
    <div className="flex flex-col h-full">
      {/* Search and Filter */}
      <div className="p-3 space-y-3 border-b">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9 h-9"
          />
        </div>
        
        <div className="flex gap-1">
          <Button
            variant={selectedFilter === 'all' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('all')}
            className="flex-1 h-7 text-xs"
          >
            All
          </Button>
          <Button
            variant={selectedFilter === 'system' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('system')}
            className="flex-1 h-7 text-xs"
          >
            System
          </Button>
          <Button
            variant={selectedFilter === 'characters' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setSelectedFilter('characters')}
            className="flex-1 h-7 text-xs"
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
              <button className="w-full flex items-center gap-3 p-3 rounded-lg bg-muted/50 border border-dashed">
                <Avatar className="h-8 w-8">
                  {isSystemAI ? (
                    <AvatarFallback className="bg-primary text-primary-foreground">
                      <CommandIcon className="h-4 w-4" />
                    </AvatarFallback>
                  ) : (
                    <AvatarFallback>{selectedCharacter?.name?.[0]}</AvatarFallback>
                  )}
                </Avatar>
                <div className="flex-1 text-left">
                  <p className="text-sm font-medium">{selectedCharacter?.name}</p>
                  <p className="text-xs text-muted-foreground">Active conversation</p>
                </div>
                <div className="h-2 w-2 bg-green-500 rounded-full" />
              </button>
            </div>
          )}

          {/* Saved conversations */}
          {filteredConversations.map((conv) => (
            <button
              key={conv.id}
              className={cn(
                "w-full flex items-center gap-3 p-3 rounded-lg hover:bg-muted/50 transition-colors group",
                selectedConversation === conv.id ? 'bg-muted' : ''
              )}
              onClick={() => loadConversation(conv.id)}
            >
              <Avatar className="h-8 w-8">
                {conv.character_id === SYSTEM_AI_ID ? (
                  <AvatarFallback className="bg-primary text-primary-foreground">
                    <CommandIcon className="h-4 w-4" />
                  </AvatarFallback>
                ) : (
                  <AvatarFallback>{conv.character_name[0]}</AvatarFallback>
                )}
              </Avatar>
              <div className="flex-1 text-left min-w-0">
                <div className="flex items-center gap-1">
                  <p className="text-sm font-medium truncate">{conv.title}</p>
                  {conv.is_pinned && (
                    <Badge variant="secondary" className="h-4 px-1 text-xs">Pin</Badge>
                  )}
                </div>
                <p className="text-xs text-muted-foreground">
                  {conv.character_name} • {conv.message_count} messages • {formatTime(conv.updated_at)}
                </p>
              </div>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 w-6 p-0 opacity-0 group-hover:opacity-100"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <MoreHorizontal className="h-3 w-3" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem>
                    <Edit3 className="h-4 w-4 mr-2" />
                    Rename
                  </DropdownMenuItem>
                  <DropdownMenuItem>
                    <Copy className="h-4 w-4 mr-2" />
                    Duplicate
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem className="text-destructive">
                    <Trash2 className="h-4 w-4 mr-2" />
                    Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </button>
          ))}

          {filteredConversations.length === 0 && (
            <div className="text-center py-8">
              <MessageSquare className="h-8 w-8 mx-auto text-muted-foreground mb-2" />
              <p className="text-sm text-muted-foreground">No conversations found</p>
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  )

  return (
    <div className="flex h-screen bg-background">
        {/* Command Palette */}
        <CommandDialog open={commandOpen} onOpenChange={setCommandOpen}>
          <CommandInput placeholder="Type a command or search..." />
          <CommandList>
            <CommandEmpty>No results found.</CommandEmpty>
            <CommandGroup heading="Quick Actions">
              <CommandItem onSelect={() => { setInputValue('Create a new character'); setCommandOpen(false) }}>
                <Users className="mr-2 h-4 w-4" />
                <span>Create Character</span>
                <CommandShortcut>⌘N</CommandShortcut>
              </CommandItem>
              <CommandItem onSelect={() => { setInputValue('Connect social media'); setCommandOpen(false) }}>
                <Share2 className="mr-2 h-4 w-4" />
                <span>Connect Social Media</span>
              </CommandItem>
              <CommandItem onSelect={() => { handleNewChat() }}>
                <MessageSquare className="mr-2 h-4 w-4" />
                <span>New Chat</span>
              </CommandItem>
            </CommandGroup>
            <CommandSeparator />
            <CommandGroup heading="Characters">
              {characters.map((char) => (
                <CommandItem key={char.id} onSelect={() => { setSelectedCharacter(char); setCommandOpen(false) }}>
                  <Bot className="mr-2 h-4 w-4" />
                  <span>{char.name}</span>
                </CommandItem>
              ))}
            </CommandGroup>
            <CommandSeparator />
            <CommandGroup heading="System">
              <CommandItem onSelect={() => { setInputValue('Show system status'); setCommandOpen(false) }}>
                <Activity className="mr-2 h-4 w-4" />
                <span>System Status</span>
              </CommandItem>
              <CommandItem onSelect={() => { setInputValue('Show analytics'); setCommandOpen(false) }}>
                <BarChart3 className="mr-2 h-4 w-4" />
                <span>Analytics</span>
              </CommandItem>
            </CommandGroup>
          </CommandList>
        </CommandDialog>

        {/* System Status Bar */}
        {showSystemStatus && (
          <div className="fixed top-0 left-0 right-0 z-50 bg-primary/10 border-b border-primary/20 px-4 py-2">
            <div className="flex items-center justify-between max-w-7xl mx-auto">
              <div className="flex items-center gap-4 text-sm">
                <div className="flex items-center gap-2">
                  {connectionStatus === 'connected' ? (
                    <><Wifi className="h-4 w-4 text-green-500" /><span className="text-green-700">System Online</span></>
                  ) : (
                    <><WifiOff className="h-4 w-4 text-red-500" /><span className="text-red-700">Connection Issues</span></>
                  )}
                </div>
                <Separator orientation="vertical" className="h-4" />
                <div className="flex items-center gap-2">
                  <Activity className="h-4 w-4 text-blue-500" />
                  <span>{characters.length - 1} Characters Active</span>
                </div>
                <Separator orientation="vertical" className="h-4" />
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-green-500" />
                  <span>89% Efficiency</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="sm" className="h-6 gap-1" onClick={() => setCommandOpen(true)}>
                      <CommandIcon className="h-3 w-3" />
                      <span className="text-xs hidden sm:inline">⌘K</span>
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Open command palette</TooltipContent>
                </Tooltip>
                <Button variant="ghost" size="sm" className="h-6" onClick={() => setShowSystemStatus(false)}>
                  <X className="h-3 w-3" />
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* Sidebar - Improved Responsive Design */}
        <div className={cn(
          "w-full sm:w-[280px] lg:w-[320px] flex-col border-r transition-all duration-300 flex",
          "sm:relative sm:translate-x-0",
          !sidebarOpen && "hidden sm:flex"
        )} style={{ marginTop: showSystemStatus ? '48px' : '0' }}>
        <div className="flex flex-col h-full">
          {/* Sidebar Header */}
          <div className="h-14 flex items-center justify-between px-4 border-b">
            <h1 className="font-semibold text-lg">AI Chat</h1>
            <div className="flex items-center gap-1">
              <Button 
                size="icon" 
                variant="ghost" 
                className="h-8 w-8"
                onClick={handleNewChat}
              >
                <PenSquare className="h-4 w-4" />
              </Button>
              <Button 
                size="icon" 
                variant="ghost" 
                className="h-8 w-8"
                onClick={() => setSidebarOpen(false)}
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </div>
          
          <ConversationsList />
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0" style={{ marginTop: showSystemStatus ? '48px' : '0' }}>
        {/* Header */}
        <div className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="h-14 flex items-center justify-between px-4">
            <div className="flex items-center gap-3">
              {!sidebarOpen && (
                <Button 
                  variant="ghost" 
                  size="icon" 
                  className="hidden md:flex h-8 w-8"
                  onClick={() => setSidebarOpen(true)}
                >
                  <Menu className="h-4 w-4" />
                </Button>
              )}
              
              {/* Mobile Menu */}
              <Sheet>
                <SheetTrigger asChild>
                  <Button variant="ghost" size="icon" className="md:hidden h-8 w-8">
                    <MessageSquare className="h-4 w-4" />
                  </Button>
                </SheetTrigger>
                <SheetContent side="left" className="w-[320px] p-0">
                  <div className="h-14 flex items-center justify-between px-4 border-b">
                    <h1 className="font-semibold text-lg">AI Chat</h1>
                    <Button 
                      size="icon" 
                      variant="ghost" 
                      className="h-8 w-8"
                      onClick={handleNewChat}
                    >
                      <PenSquare className="h-4 w-4" />
                    </Button>
                  </div>
                  <ConversationsList />
                </SheetContent>
              </Sheet>

              {selectedCharacter && (
                <div className="flex items-center gap-3">
                  <Avatar className="h-9 w-9">
                    {isSystemAI ? (
                      <AvatarFallback className="bg-primary text-primary-foreground">
                        <CommandIcon className="h-5 w-5" />
                      </AvatarFallback>
                    ) : (
                      <AvatarFallback className="bg-muted">
                        {selectedCharacter.name[0]}
                      </AvatarFallback>
                    )}
                  </Avatar>
                  <div>
                    <h2 className="text-sm font-semibold">
                      {selectedCharacter.name}
                    </h2>
                    <p className="text-xs text-muted-foreground">
                      {isSystemAI ? 'System Assistant' : `AI Character • ${selectedCharacter.expertise?.slice(0, 2).join(', ') || 'AI Assistant'}`}
                    </p>
                  </div>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              {/* Quick Command Search */}
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="hidden sm:flex gap-2 text-muted-foreground"
                    onClick={() => setCommandOpen(true)}
                  >
                    <Search className="h-4 w-4" />
                    <span className="text-xs">Search...</span>
                    <Badge variant="secondary" className="h-5 px-1.5 text-xs font-mono">
                      ⌘K
                    </Badge>
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Open command palette (⌘K)</TooltipContent>
              </Tooltip>

              {/* Mobile Command Button */}
              <Button 
                variant="outline" 
                size="icon" 
                className="sm:hidden h-8 w-8"
                onClick={() => setCommandOpen(true)}
              >
                <Search className="h-4 w-4" />
              </Button>

              {/* Character Selector */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" size="sm" className="gap-2">
                    <Bot className="h-4 w-4" />
                    <span className="hidden sm:inline">Switch Character</span>
                    <span className="sm:hidden">Switch</span>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-64">
                  {characters.map((char) => (
                    <DropdownMenuItem
                      key={char.id}
                      onClick={() => {
                        setSelectedCharacter(char)
                        setMessages([])
                        setSelectedConversation(null)
                      }}
                      className="flex items-center gap-3 p-3"
                    >
                      <Avatar className="h-8 w-8">
                        {char.id === SYSTEM_AI_ID ? (
                          <AvatarFallback className="bg-primary text-primary-foreground">
                            <CommandIcon className="h-4 w-4" />
                          </AvatarFallback>
                        ) : (
                          <AvatarFallback>{char.name[0]}</AvatarFallback>
                        )}
                      </Avatar>
                      <div className="flex-1">
                        <div className="font-medium">{char.name}</div>
                        <div className="text-xs text-muted-foreground">
                          {char.id === SYSTEM_AI_ID ? 'System AI' : 'AI Character'}
                        </div>
                      </div>
                      {selectedCharacter?.id === char.id && (
                        <div className="h-2 w-2 bg-primary rounded-full" />
                      )}
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </div>

        {/* Messages Area */}
        <ScrollArea className="flex-1">
          <div className="max-w-4xl mx-auto px-4">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center min-h-[calc(100vh-8rem)] p-4 text-center">
                {/* Onboarding Flow */}
                {showOnboarding && isSystemAI ? (
                  <div className="max-w-4xl w-full space-y-8">
                    <div className="text-center mb-8">
                      <div className="h-24 w-24 rounded-3xl bg-gradient-to-br from-primary via-primary/80 to-primary/60 flex items-center justify-center mb-6 mx-auto shadow-xl">
                        <Sparkles className="h-12 w-12 text-primary-foreground" />
                      </div>
                      <h1 className="text-3xl font-bold mb-4 bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">
                        Welcome to AI Character System! 🎉
                      </h1>
                      <p className="text-lg text-muted-foreground max-w-2xl mx-auto leading-relaxed">
                        Let's get you started with your personal AI assistant ecosystem. Follow these steps to unlock the full potential.
                      </p>
                    </div>

                    {/* Onboarding Steps */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                      {onboardingSteps.map((step, index) => (
                        <Card key={index} className={cn(
                          "relative overflow-hidden transition-all duration-300 hover:shadow-lg",
                          index === onboardingStep ? "ring-2 ring-primary/50 bg-primary/5" : "hover:bg-muted/30"
                        )}>
                          <CardHeader className="pb-4">
                            <div className="flex items-center gap-3 mb-3">
                              <div className={cn(
                                "h-12 w-12 rounded-xl flex items-center justify-center",
                                index === onboardingStep ? "bg-primary text-primary-foreground" : "bg-muted"
                              )}>
                                <step.icon className="h-6 w-6" />
                              </div>
                              <div className="flex-1">
                                <Badge variant={index === onboardingStep ? "default" : "secondary"} className="mb-2">
                                  Step {index + 1}
                                </Badge>
                                <CardTitle className="text-base leading-tight">{step.title}</CardTitle>
                              </div>
                            </div>
                            <p className="text-sm text-muted-foreground">{step.description}</p>
                          </CardHeader>
                          <CardContent className="pt-0">
                            <div className="space-y-2">
                              {step.tasks.map((task) => (
                                <div key={task.id} className="flex items-center gap-3 p-2 rounded-lg hover:bg-muted/50">
                                  <div className={cn(
                                    "h-4 w-4 rounded-full border-2 flex items-center justify-center",
                                    task.completed ? "bg-green-500 border-green-500" : "border-muted-foreground/50"
                                  )}>
                                    {task.completed && <CheckCircle2 className="h-3 w-3 text-white" />}
                                  </div>
                                  <span className={cn(
                                    "text-xs flex-1",
                                    task.completed ? "line-through text-muted-foreground" : ""
                                  )}>
                                    {task.text}
                                  </span>
                                  <Badge variant={task.priority === 'high' ? 'destructive' : task.priority === 'medium' ? 'default' : 'secondary'} className="h-4 px-1.5 text-xs">
                                    {task.priority}
                                  </Badge>
                                </div>
                              ))}
                            </div>
                            <Button 
                              variant={index === onboardingStep ? "default" : "outline"} 
                              size="sm" 
                              className="w-full mt-4"
                              onClick={() => setOnboardingStep(index)}
                            >
                              {index === onboardingStep ? 'Continue' : 'Start Step'}
                              <ArrowRight className="h-3 w-3 ml-1" />
                            </Button>
                          </CardContent>
                        </Card>
                      ))}
                    </div>

                    <div className="flex items-center justify-center gap-4 pt-6">
                      <Button variant="outline" onClick={() => setShowOnboarding(false)}>
                        Skip Onboarding
                      </Button>
                      <Button onClick={() => setInputValue('Help me get started')}>
                        <MessageSquare className="h-4 w-4 mr-2" />
                        Start Chatting
                      </Button>
                    </div>
                  </div>
                ) : (
                  /* Regular Empty State */
                  <div className="max-w-4xl w-full">
                    <div className="mb-8">
                      <div className="h-20 w-20 rounded-2xl bg-gradient-to-br from-primary to-primary/60 flex items-center justify-center mb-6 mx-auto shadow-lg">
                        {isSystemAI ? (
                          <CommandIcon className="h-10 w-10 text-primary-foreground" />
                        ) : (
                          <Bot className="h-10 w-10 text-primary-foreground" />
                        )}
                      </div>
                      <h2 className="text-2xl font-bold mb-3">
                        {isSystemAI ? 'AI Character System' : `Chat with ${selectedCharacter?.name}`}
                      </h2>
                      <p className="text-muted-foreground max-w-md mx-auto leading-relaxed">
                        {isSystemAI 
                          ? 'Your personal AI assistant for managing characters, automation, analytics, and system controls. Ask me anything!'
                          : `Start a natural conversation with ${selectedCharacter?.name}. They're ready to chat about their areas of expertise.`
                        }
                      </p>
                      {conversations.length === 0 && isSystemAI && (
                        <Button variant="outline" size="sm" className="mt-4" onClick={() => setShowOnboarding(true)}>
                          <HelpCircle className="h-4 w-4 mr-2" />
                          Show Getting Started Guide
                        </Button>
                      )}
                    </div>

                    {/* Proactive Suggestions */}
                    {suggestions.length > 0 && (
                      <div className="mb-8">
                        <div className="flex items-center gap-2 mb-4">
                          <Lightbulb className="h-5 w-5 text-amber-500" />
                          <h3 className="font-semibold text-sm">Suggested Actions</h3>
                        </div>
                        <div className="flex flex-wrap gap-2 justify-center">
                          {suggestions.map((suggestion, index) => (
                            <Button
                              key={index}
                              variant="outline"
                              size="sm"
                              className="text-xs hover:bg-primary/10 hover:border-primary/50"
                              onClick={() => setInputValue(suggestion)}
                            >
                              {suggestion}
                            </Button>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* System AI Quick Actions with Visual Hierarchy */}
                    {isSystemAI && (
                      <div className="space-y-6">
                        {/* High Priority Actions */}
                        <div>
                          <div className="flex items-center gap-2 mb-4">
                            <Star className="h-5 w-5 text-amber-500" />
                            <h3 className="font-semibold">Essential Actions</h3>
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {systemPrompts.filter(p => p.priority === 'high').map((prompt) => (
                              <Card
                                key={prompt.id}
                                className="cursor-pointer hover:shadow-xl transition-all duration-300 hover:scale-[1.02] border-2 hover:border-primary/50 bg-gradient-to-br from-background to-muted/30"
                                onClick={() => setInputValue(prompt.examples[0])}
                              >
                                <CardContent className="p-6">
                                  <div className="flex items-center gap-3 mb-4">
                                    <div className="h-12 w-12 rounded-xl bg-primary/15 flex items-center justify-center ring-2 ring-primary/20">
                                      <prompt.icon className="h-6 w-6 text-primary" />
                                    </div>
                                    <div className="flex-1">
                                      <div className="flex items-center gap-2 mb-1">
                                        <h3 className="font-semibold">{prompt.title}</h3>
                                        {prompt.badge && (
                                          <Badge variant="default" className="h-5 text-xs">
                                            {prompt.badge}
                                          </Badge>
                                        )}
                                      </div>
                                    </div>
                                  </div>
                                  <p className="text-sm text-muted-foreground mb-4">{prompt.description}</p>
                                  <div className="space-y-2">
                                    {prompt.examples.slice(0, 2).map((example, idx) => (
                                      <div key={idx} className="text-xs p-3 bg-muted/50 rounded-lg border text-left hover:bg-muted transition-colors">
                                        <MessageSquare className="h-3 w-3 inline mr-2 text-muted-foreground" />
                                        "{example}"
                                      </div>
                                    ))}
                                  </div>
                                </CardContent>
                              </Card>
                            ))}
                          </div>
                        </div>

                        {/* Other Actions */}
                        <div>
                          <div className="flex items-center gap-2 mb-4">
                            <Zap className="h-5 w-5 text-blue-500" />
                            <h3 className="font-semibold">More Actions</h3>
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                            {systemPrompts.filter(p => p.priority !== 'high').map((prompt) => (
                              <Card
                                key={prompt.id}
                                className="cursor-pointer hover:shadow-md transition-all duration-200 hover:scale-[1.02] hover:border-primary/30"
                                onClick={() => setInputValue(prompt.examples[0])}
                              >
                                <CardContent className="p-4">
                                  <div className="flex items-center gap-3 mb-3">
                                    <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                                      <prompt.icon className="h-5 w-5 text-primary" />
                                    </div>
                                    <div className="flex-1">
                                      <div className="flex items-center gap-2">
                                        <h3 className="font-semibold text-sm">{prompt.title}</h3>
                                        {prompt.badge && (
                                          <Badge variant="secondary" className="h-4 px-1.5 text-xs">
                                            {prompt.badge}
                                          </Badge>
                                        )}
                                      </div>
                                    </div>
                                  </div>
                                  <p className="text-xs text-muted-foreground mb-3">{prompt.description}</p>
                                  <div className="text-xs p-2 bg-muted rounded text-left">
                                    "{prompt.examples[0]}"
                                  </div>
                                </CardContent>
                              </Card>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-6 py-6">
                {messages.map((message, index) => (
                  <div key={message.id} className="flex gap-4 max-w-3xl mx-auto">
                    <Avatar className="h-9 w-9 shrink-0">
                      {message.role === 'user' ? (
                        <AvatarFallback className="bg-muted">
                          <User className="h-4 w-4" />
                        </AvatarFallback>
                      ) : message.character_id === SYSTEM_AI_ID ? (
                        <AvatarFallback className="bg-primary text-primary-foreground">
                          <CommandIcon className="h-4 w-4" />
                        </AvatarFallback>
                      ) : (
                        <AvatarFallback className="bg-muted">
                          {selectedCharacter?.name[0]}
                        </AvatarFallback>
                      )}
                    </Avatar>
                    
                    <div className="flex-1 space-y-2 group">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold">
                          {message.role === 'user' ? 'You' : selectedCharacter?.name}
                        </span>
                        <span className="text-xs text-muted-foreground">
                          {formatTime(message.timestamp)}
                        </span>
                        {message.role === 'assistant' && message.character_id === SYSTEM_AI_ID && (
                          <Badge variant="secondary" className="h-4 px-1.5 text-xs">
                            <Sparkles className="h-3 w-3 mr-1" />
                            System AI
                          </Badge>
                        )}
                      </div>
                      
                      {message.metadata?.thinking && (
                        <div className="text-xs text-muted-foreground italic p-3 bg-gradient-to-r from-muted/50 to-muted/30 rounded-lg border-l-2 border-primary/30">
                          <Brain className="h-3 w-3 inline mr-2" />
                          💭 {message.metadata.thinking}
                        </div>
                      )}
                      
                      <div className="prose prose-sm max-w-none dark:prose-invert">
                        <div className="whitespace-pre-wrap">{message.content}</div>
                      </div>
                      
                      {message.role === 'assistant' && (
                        <div className="flex items-center gap-1 pt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-7 gap-1 hover:bg-muted/80">
                                <Copy className="h-3 w-3" />
                                <span className="sr-only sm:not-sr-only text-xs">Copy</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Copy message</TooltipContent>
                          </Tooltip>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-7 gap-1 hover:bg-green-50 hover:text-green-600">
                                <ThumbsUp className="h-3 w-3" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Helpful response</TooltipContent>
                          </Tooltip>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-7 gap-1 hover:bg-red-50 hover:text-red-600">
                                <ThumbsDown className="h-3 w-3" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Needs improvement</TooltipContent>
                          </Tooltip>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-7 gap-1 hover:bg-blue-50 hover:text-blue-600">
                                <RefreshCw className="h-3 w-3" />
                                <span className="sr-only sm:not-sr-only text-xs">Regenerate</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Generate new response</TooltipContent>
                          </Tooltip>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-7 gap-1 hover:bg-purple-50 hover:text-purple-600">
                                <Bookmark className="h-3 w-3" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Save response</TooltipContent>
                          </Tooltip>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                
                {isLoading && (
                  <div className="flex gap-4 max-w-3xl mx-auto">
                    <Avatar className="h-9 w-9 shrink-0">
                      <AvatarFallback className={isSystemAI ? "bg-primary text-primary-foreground" : "bg-muted"}>
                        {isSystemAI ? <CommandIcon className="h-4 w-4" /> : selectedCharacter?.name[0]}
                      </AvatarFallback>
                    </Avatar>
                    <div className="flex-1 space-y-2">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold">{selectedCharacter?.name}</span>
                        <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />
                      </div>
                      <div className="flex gap-1 items-center">
                        <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce" />
                        <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce delay-100" />
                        <div className="h-2 w-2 bg-muted-foreground rounded-full animate-bounce delay-200" />
                        <span className="text-xs text-muted-foreground ml-2">
                          {isSystemAI ? 'Processing system request...' : 'Thinking...'}
                        </span>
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
          <div className="max-w-3xl mx-auto p-4">
            {/* Typing indicator */}
            {isTyping && (
              <div className="mb-3 flex items-center gap-2 text-xs text-muted-foreground">
                <div className="flex gap-1">
                  <div className="h-1.5 w-1.5 bg-primary rounded-full animate-bounce" />
                  <div className="h-1.5 w-1.5 bg-primary rounded-full animate-bounce delay-100" />
                  <div className="h-1.5 w-1.5 bg-primary rounded-full animate-bounce delay-200" />
                </div>
                <span>{selectedCharacter?.name} is typing...</span>
              </div>
            )}
            
            {/* Suggestions Pills */}
            {inputValue.length === 0 && suggestions.length > 0 && (
              <div className="mb-3">
                <div className="flex flex-wrap gap-2">
                  {suggestions.slice(0, 3).map((suggestion, index) => (
                    <Button
                      key={index}
                      variant="outline"
                      size="sm"
                      className="h-7 text-xs rounded-full border-dashed hover:border-solid hover:bg-primary/5"
                      onClick={() => setInputValue(suggestion)}
                    >
                      <Lightbulb className="h-3 w-3 mr-1" />
                      {suggestion}
                    </Button>
                  ))}
                </div>
              </div>
            )}
            
            <div className="relative">
              <Textarea
                ref={textareaRef}
                placeholder={`Message ${selectedCharacter?.name || 'AI'}... ${isSystemAI ? '(Try: "Create a character" or "Show status")' : ''}`}
                value={inputValue}
                onChange={(e) => {
                  setInputValue(e.target.value)
                  // Simulate typing indicator
                  if (e.target.value.length > 0 && !isTyping) {
                    setIsTyping(true)
                    setTimeout(() => setIsTyping(false), 2000)
                  }
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    handleSendMessage()
                  }
                  if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
                    e.preventDefault()
                    setCommandOpen(true)
                  }
                }}
                className="resize-none min-h-[52px] max-h-[200px] pr-24 rounded-xl border-2 focus:border-primary transition-all duration-200 focus:shadow-lg focus:shadow-primary/10"
                rows={1}
              />
              
              {/* Input Actions */}
              <div className="absolute bottom-2 right-2 flex items-center gap-1">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="icon" className="h-7 w-7 text-muted-foreground hover:text-foreground">
                      <Mic className="h-3 w-3" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Voice input (coming soon)</TooltipContent>
                </Tooltip>
                
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="icon" className="h-7 w-7 text-muted-foreground hover:text-foreground">
                      <Image className="h-3 w-3" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Attach image</TooltipContent>
                </Tooltip>
                
                <Button 
                  onClick={handleSendMessage}
                  disabled={!inputValue.trim() || isLoading}
                  size="icon"
                  className="h-8 w-8 rounded-lg ml-1 shadow-md hover:shadow-lg transition-all duration-200"
                >
                  {isLoading ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </div>
            
            <div className="flex items-center justify-between mt-3 text-xs text-muted-foreground">
              <div className="flex items-center gap-4">
                <span>Press Enter to send, Shift + Enter for new line</span>
                <Separator orientation="vertical" className="h-3" />
                <Button variant="ghost" size="sm" className="h-5 text-xs p-0" onClick={() => setCommandOpen(true)}>
                  <CommandIcon className="h-3 w-3 mr-1" />
                  ⌘K for commands
                </Button>
              </div>
              <div className="flex items-center gap-2">
                {connectionStatus === 'connected' ? (
                  <div className="flex items-center gap-1">
                    <div className="h-2 w-2 bg-green-500 rounded-full animate-pulse" />
                    <span>Online</span>
                  </div>
                ) : (
                  <div className="flex items-center gap-1">
                    <div className="h-2 w-2 bg-red-500 rounded-full" />
                    <span>Offline</span>
                  </div>
                )}
                {isSystemAI && (
                  <Badge variant="secondary" className="gap-1 h-5">
                    <Sparkles className="h-3 w-3" />
                    System AI
                  </Badge>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
  )
}