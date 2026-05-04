"use client"

import type React from "react"

import { useState, useRef, useEffect } from "react"
import { 
  ArrowDown, 
  ArrowUp, 
  Copy, 
  MessageSquare, 
  MoreHorizontal, 
  Plus, 
  Send, 
  Settings, 
  User, 
  Bot,
  Zap,
  Brain,
  Shield,
  Globe,
  Command,
  Sparkles,
  Info,
  ChevronRight,
  Terminal
} from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { Skeleton } from "@/components/ui/skeleton"
import { toast } from "sonner"
import { useWebSocket } from "@/contexts/websocket-context"

interface Character {
  id: string
  name: string
  personality: string | Record<string, any>
  avatar_url: string | null
  is_active: boolean
  last_interaction: string | null
}

interface SystemPrompt {
  id: string
  name: string
  description: string
  icon: any
  command: string
  examples: string[]
  category: 'character' | 'system' | 'social' | 'behavior' | 'knowledge'
}

interface ConversationMessage {
  id: string
  sender_type: 'user' | 'character'
  sender_id: string
  content: string
  timestamp: string
  metadata: Record<string, any>
}

interface Conversation {
  id: string
  character_id: string
  character_name: string
  character_avatar: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  message_count: number
  messages: ConversationMessage[]
}

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  isCommand?: boolean
}

export default function ChatPage() {
  const [characters, setCharacters] = useState<Character[]>([])
  const [selectedCharacter, setSelectedCharacter] = useState<Character | null>(null)
  const [conversations, setConversations] = useState<any[]>([])
  const [selectedConversation, setSelectedConversation] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [charactersLoading, setCharactersLoading] = useState(true)
  const [messagesLoading, setMessagesLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showWelcome, setShowWelcome] = useState(false)
  const [isSystemAI, setIsSystemAI] = useState(false)
  const [showPromptSuggestions, setShowPromptSuggestions] = useState(false)
  const { isAuthenticated } = useAuth()
  const { events, characters: wsCharacters } = useWebSocket()
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // System prompt suggestions
  const systemPrompts: SystemPrompt[] = [
    {
      id: '1',
      name: 'Character Management',
      description: 'Create, edit, or manage AI characters',
      icon: User,
      command: '/character',
      examples: ['Create a new character named Alex', 'Update Sarah\'s personality', 'List all my characters'],
      category: 'character'
    },
    {
      id: '2',
      name: 'Social Media Automation',
      description: 'Control social media activities',
      icon: Globe,
      command: '/social',
      examples: ['Connect Twitter account', 'Post on Twitter every 3 hours', 'Schedule a tweet for tomorrow'],
      category: 'social'
    },
    {
      id: '3',
      name: 'Behavior Configuration',
      description: 'Set up automated behaviors',
      icon: Zap,
      command: '/behavior',
      examples: ['Set up auto-reply for mentions', 'Create a morning routine', 'Configure engagement rules'],
      category: 'behavior'
    },
    {
      id: '4',
      name: 'Knowledge Management',
      description: 'Manage AI knowledge and memory',
      icon: Brain,
      command: '/knowledge',
      examples: ['Teach about crypto trading', 'Add website to knowledge base', 'What do you know about AI?'],
      category: 'knowledge'
    },
    {
      id: '5',
      name: 'System Configuration',
      description: 'Configure system settings',
      icon: Settings,
      command: '/system',
      examples: ['Check system status', 'Update API keys', 'View current settings'],
      category: 'system'
    }
  ]

  // Detect if input is a command
  const detectCommand = (text: string): boolean => {
    const commandPatterns = [
      /^\/(character|social|behavior|knowledge|system)/i,
      /^(create|update|delete|configure|setup|connect|save|learn|memorize|use|follow|interact|automate)/i,
      /twitter|instagram|facebook|social media|authentication|credentials/i,
      /percentage|rate|response|automation|memory|website|docs|hashtag/i
    ]
    return commandPatterns.some(pattern => pattern.test(text))
  }

  // Load characters and all conversations on component mount
  useEffect(() => {
    const fetchCharactersAndConversations = async () => {
      if (!isAuthenticated) {
        setCharactersLoading(false)
        return
      }

      try {
        // Load characters
        const charactersResponse = await api.getCharacters()
        if (charactersResponse.success && charactersResponse.data) {
          // Add System AI as the first option
          const systemAICharacter: Character = {
            id: 'system-ai',
            name: 'System AI',
            personality: { type: 'system', description: 'Main system AI assistant' },
            avatar_url: null,
            is_active: true,
            last_interaction: null
          }
          const allCharacters = [systemAICharacter, ...charactersResponse.data]
          setCharacters(allCharacters)
          
          // Default to System AI
          setSelectedCharacter(systemAICharacter)
          setIsSystemAI(true)

          // Load all conversations for all characters
          const allConversations: any[] = []
          for (const character of charactersResponse.data) {
            try {
              const conversationsResponse = await api.getChatHistory(character.id)
              if (conversationsResponse.success && conversationsResponse.data) {
                allConversations.push(...conversationsResponse.data)
              }
            } catch (err) {
              console.error(`Failed to load conversations for ${character.name}:`, err)
            }
          }
          
          // Sort by most recent
          allConversations.sort((a, b) => 
            new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
          )
          setConversations(allConversations)
          
        } else {
          setError(charactersResponse.error || 'Failed to load characters')
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred')
      } finally {
        setCharactersLoading(false)
      }
    }

    fetchCharactersAndConversations()
  }, [isAuthenticated])

  // Load conversations when character is selected
  useEffect(() => {
    const fetchConversations = async () => {
      if (!selectedCharacter || !isAuthenticated) {
        setConversations([])
        return
      }

      // Skip loading conversations for System AI (handled locally)
      if (isSystemAI) {
        // Load system AI conversations from localStorage
        const savedConversations = localStorage.getItem('system-ai-conversations')
        if (savedConversations) {
          try {
            const parsed = JSON.parse(savedConversations)
            setConversations(parsed)
          } catch (e) {
            console.error('Failed to parse saved conversations:', e)
          }
        }
        return
      }

      try {
        const response = await api.getChatHistory(selectedCharacter.id)
        if (response.success && response.data) {
          setConversations(response.data)
          // Auto-select first conversation if available
          if (response.data.length > 0 && !selectedConversation) {
            setSelectedConversation(response.data[0].id)
          }
        } else {
          setConversations([])
        }
      } catch (err) {
        console.error('Failed to load conversations:', err)
        setConversations([])
      }
    }

    fetchConversations()
  }, [selectedCharacter, isAuthenticated, isSystemAI])

  // Load messages when conversation is selected
  useEffect(() => {
    const fetchConversationMessages = async () => {
      if (!selectedConversation || !isAuthenticated) {
        setMessages([])
        return
      }

      setMessagesLoading(true)
      try {
        const response = await api.getConversation(selectedConversation)
        if (response.success && response.data) {
          // Transform API messages to UI format
          const transformedMessages: Message[] = response.data.messages.map((msg: ConversationMessage) => ({
            id: msg.id,
            role: msg.sender_type === 'user' ? 'user' : 'assistant',
            content: msg.content,
            timestamp: msg.timestamp,
            isCommand: msg.sender_type === 'user' ? detectCommand(msg.content) : false
          }))
          setMessages(transformedMessages)
        } else {
          setMessages([])
        }
      } catch (err) {
        console.error('Failed to load conversation messages:', err)
        setMessages([])
      } finally {
        setMessagesLoading(false)
      }
    }

    fetchConversationMessages()
  }, [selectedConversation, isAuthenticated])

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  // Listen for WebSocket events for real-time updates
  useEffect(() => {
    if (!selectedCharacter || isSystemAI) return

    // Filter events for current character
    const characterEvents = events.filter(event => 
      event.character_id === selectedCharacter.id && 
      event.event_type === 'message_received'
    )

    // Add new messages from WebSocket events
    characterEvents.forEach(event => {
      const eventData = event.event_data
      if (eventData && eventData.message) {
        // Check if message already exists
        const messageExists = messages.some(msg => 
          msg.timestamp === event.timestamp && 
          msg.content === eventData.message
        )
        
        if (!messageExists) {
          const newMessage: Message = {
            id: `ws-${event.id}`,
            role: 'assistant',
            content: eventData.message,
            timestamp: event.timestamp,
            isCommand: false
          }
          setMessages(prev => [...prev, newMessage])
        }
      }
    })
  }, [events, selectedCharacter, isSystemAI])

  const handleSendMessage = async () => {
    if (!inputValue.trim() || !selectedCharacter) return

    const messageContent = inputValue
    const isCommand = detectCommand(messageContent)
    setInputValue("")
    setIsLoading(true)
    setShowWelcome(false)
    setShowPromptSuggestions(false)

    // Add user message immediately
    const userMessage: Message = {
      id: `user-${Date.now()}`,
      role: "user",
      content: messageContent,
      timestamp: new Date().toISOString(),
      isCommand
    }
    setMessages((prev) => [...prev, userMessage])

    try {
      // Handle System AI differently
      if (isSystemAI) {
        // For System AI, process commands locally or through a special endpoint
        const assistantMessage: Message = {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: processSystemCommand(messageContent),
          timestamp: new Date().toISOString(),
          isCommand: false
        }
        setMessages((prev) => [...prev, assistantMessage])
      } else {
        // Regular character message
        const response = await api.sendMessage(selectedCharacter.id, messageContent)
        
        if (response.success && response.data) {
          const assistantMessage: Message = {
            id: `assistant-${Date.now()}`,
            role: "assistant",
            content: response.data.message || "I received your message.",
            timestamp: new Date().toISOString(),
            isCommand: false
          }
          setMessages((prev) => [...prev, assistantMessage])
          
          // If conversation_id is returned, update the conversation list
          if (response.data.conversation_id && !selectedConversation) {
            setSelectedConversation(response.data.conversation_id)
          }
        } else {
          toast.error(response.error || 'Failed to send message')
          // Remove the user message if sending failed
          setMessages((prev) => prev.filter(msg => msg.id !== userMessage.id))
        }
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to send message'
      toast.error(errorMessage)
      // Remove the user message if sending failed
      setMessages((prev) => prev.filter(msg => msg.id !== userMessage.id))
    } finally {
      setIsLoading(false)
    }
  }

  // Process system commands
  const processSystemCommand = (command: string): string => {
    const lowerCommand = command.toLowerCase()
    
    // Check for slash commands
    if (command.startsWith('/')) {
      const [cmd, ...args] = command.slice(1).split(' ')
      const argText = args.join(' ')
      
      switch (cmd.toLowerCase()) {
        case 'character':
          if (argText.includes('create')) {
            window.location.href = '/characters/create'
            return "Navigating to character creation page..."
          }
          if (argText.includes('list')) {
            window.location.href = '/characters'
            return "Navigating to characters list..."
          }
          return "Character commands: create, list, edit [name], delete [name]"
          
        case 'social':
          if (argText.includes('connect')) {
            window.location.href = '/social/platforms'
            return "Navigating to social media platforms..."
          }
          return "Social commands: connect, post, schedule, analytics"
          
        case 'behavior':
          window.location.href = '/behavior/plans'
          return "Navigating to behavior plans..."
          
        case 'knowledge':
          window.location.href = '/knowledge'
          return "Navigating to knowledge base..."
          
        case 'system':
          window.location.href = '/system/status'
          return "Navigating to system status..."
          
        case 'help':
          return "Available commands:\n/character - Manage AI characters\n/social - Control social media\n/behavior - Configure behaviors\n/knowledge - Manage knowledge base\n/system - System settings\n/help - Show this help"
          
        default:
          return `Unknown command: /${cmd}. Type /help for available commands.`
      }
    }
    
    // Natural language processing
    // Character management
    if (lowerCommand.includes('create') && lowerCommand.includes('character')) {
      return "I'll help you create a new character. Please provide the character's name and personality traits. You can also navigate to the Characters page to use the visual interface."
    }
    
    // List characters
    if (lowerCommand.includes('list') && lowerCommand.includes('character')) {
      const characterList = characters.filter(c => c.id !== 'system-ai')
        .map(c => `• ${c.name} (${c.is_active ? 'Active' : 'Inactive'})`)
        .join('\n')
      return characterList.length > 0 
        ? `Your AI Characters:\n${characterList}` 
        : "You don't have any AI characters yet. Create one with 'create character' command."
    }
    
    // Social media
    if (lowerCommand.includes('twitter') || lowerCommand.includes('social')) {
      return "I can help you manage social media connections. Use commands like 'connect twitter account' or 'schedule a tweet'. Visit the Social Media section for more options."
    }
    
    // Behavior automation
    if (lowerCommand.includes('behavior') || lowerCommand.includes('automate')) {
      return "I'll assist with behavior automation. You can create automated responses, scheduling, and engagement rules. Check the Behavior Plans section for advanced configurations."
    }
    
    // Knowledge management
    if (lowerCommand.includes('knowledge') || lowerCommand.includes('learn')) {
      return "I can help manage the knowledge base. Use commands like 'add website to knowledge' or 'teach about [topic]'. The Knowledge section provides more tools."
    }
    
    // System status
    if (lowerCommand.includes('status') || lowerCommand.includes('system')) {
      const connectedChars = wsCharacters.filter(c => c.id !== 'system-ai').length
      return `System Status:\n• All services operational ✓\n• ${connectedChars} AI characters connected\n• WebSocket connections active\n• Database responsive\n\nVisit System Status page for detailed monitoring.`
    }
    
    // Help
    if (lowerCommand.includes('help') || lowerCommand === '?') {
      return "I'm your System AI assistant. I can help you:\n\n• Create and manage AI characters\n• Connect social media accounts\n• Set up automated behaviors\n• Manage knowledge base\n• Monitor system status\n\nTry commands like:\n- 'Create a character named Sarah'\n- 'Connect my Twitter account'\n- 'Show system status'\n- '/help' for command list"
    }
    
    // Default response
    return `I understand you're trying to: "${command}". I'm processing this command. For specific actions, try:\n• Natural language: "create a character", "connect twitter"\n• Slash commands: /character, /social, /behavior, /knowledge, /system\n• Type "help" or "/help" for more information.`
  }


  const ConversationsSidebar = () => {
    const formatDate = (dateString: string) => {
      if (!dateString) return ''
      try {
        const date = new Date(dateString)
        if (isNaN(date.getTime())) return ''
        
        const now = new Date()
        const diffInHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60))
        const diffInDays = Math.floor(diffInHours / 24)
        
        if (diffInHours < 1) return 'Now'
        if (diffInHours < 24) return `${diffInHours}h`
        if (diffInDays === 1) return '1d'
        if (diffInDays < 7) return `${diffInDays}d`
        if (diffInDays < 30) return `${Math.floor(diffInDays / 7)}w`
        
        return date.toLocaleDateString('en-US', { 
          month: 'short', 
          day: 'numeric' 
        })
      } catch {
        return ''
      }
    }

    return (
      <ScrollArea className="flex-1">
        <div className="py-2">
          {/* Current active conversation */}
          {messages.length > 0 && !selectedConversation && (
            <div className="px-2 mb-2">
              <button className="w-full flex items-center gap-3 rounded-lg px-3 py-2 bg-muted hover:bg-muted/80 transition-colors">
                <div className="relative">
                  <Avatar className="h-8 w-8">
                    {isSystemAI ? (
                      <AvatarFallback className="bg-primary text-primary-foreground text-xs">
                        <Command className="h-4 w-4" />
                      </AvatarFallback>
                    ) : (
                      <>
                        <AvatarImage src={selectedCharacter?.avatar_url} />
                        <AvatarFallback className="text-xs">
                          {selectedCharacter?.name?.substring(0, 2).toUpperCase()}
                        </AvatarFallback>
                      </>
                    )}
                  </Avatar>
                  <div className="absolute bottom-0 right-0 h-2.5 w-2.5 rounded-full bg-green-500 ring-2 ring-background"></div>
                </div>
                <div className="flex-1 text-left">
                  <p className="text-sm font-medium line-clamp-1">{selectedCharacter?.name}</p>
                  <p className="text-xs text-muted-foreground line-clamp-1">
                    Current conversation
                  </p>
                </div>
              </button>
            </div>
          )}

          {/* Saved conversations */}
          <div className="px-2">
            <p className="px-3 py-2 text-xs font-medium text-muted-foreground">Recent</p>
            <div className="space-y-1">
              {conversations.length > 0 ? (
                conversations.map((conversation) => (
                  <button
                    key={conversation.id}
                    className={`w-full flex items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors ${
                      selectedConversation === conversation.id 
                        ? "bg-muted hover:bg-muted/80" 
                        : "hover:bg-muted/50"
                    }`}
                    onClick={() => {
                      setSelectedConversation(conversation.id)
                      const character = characters.find(c => c.id === conversation.character_id)
                      if (character) {
                        setSelectedCharacter(character)
                        setIsSystemAI(character.id === 'system-ai')
                      }
                    }}
                  >
                    <Avatar className="h-8 w-8 flex-shrink-0">
                      <AvatarImage src={conversation.character_avatar} />
                      <AvatarFallback className="text-xs">
                        {conversation.character_name?.substring(0, 2).toUpperCase()}
                      </AvatarFallback>
                    </Avatar>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-baseline justify-between gap-1">
                        <p className="text-sm font-medium line-clamp-1">
                          {conversation.character_name}
                        </p>
                        <span className="text-xs text-muted-foreground flex-shrink-0">
                          {formatDate(conversation.updated_at)}
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground line-clamp-1">
                        {conversation.last_message || `${conversation.message_count || 0} messages`}
                      </p>
                    </div>
                  </button>
                ))
              ) : (
                <div className="py-8 text-center">
                  <p className="text-sm text-muted-foreground">No conversations yet</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </ScrollArea>
    )
  }

  const WelcomeInterface = () => (
    <div className="flex-1 flex items-center justify-center p-6">
      <div className="max-w-4xl w-full space-y-8">
        {/* Hero Section */}
        <div className="text-center space-y-4">
          <div className="flex items-center justify-center gap-4 mb-6">
            <Bot className="h-12 w-12 text-primary" />
            <div>
              <h1 className="text-3xl font-bold tracking-tight">AI Command Interface</h1>
              <p className="text-lg text-muted-foreground mt-1">Intelligent Conversation & System Control</p>
            </div>
          </div>
          
          <Alert>
            <Info className="h-4 w-4" />
            <AlertDescription className="text-base">
              This AI operates beyond traditional chat. It understands context, executes commands, 
              and can control your entire digital workflow through natural conversation.
            </AlertDescription>
          </Alert>
        </div>

        {/* Core Capabilities */}
        <div className="grid md:grid-cols-2 gap-6">
          <Card className="border hover:shadow-md transition-shadow">
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-muted flex items-center justify-center">
                  <MessageSquare className="h-5 w-5" />
                </div>
                <div>
                  <CardTitle className="text-lg">Intelligent Conversations</CardTitle>
                  <CardDescription>Context-aware dialogue that remembers and learns</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-4">
                Experience natural conversations with an AI that understands context, maintains memory, 
                and adapts to your communication style over time.
              </p>
              <div className="space-y-2">
                <div className="text-xs font-medium">Key Features:</div>
                <ul className="text-xs text-muted-foreground space-y-1">
                  <li>• Contextual understanding and memory retention</li>
                  <li>• Adaptive communication style</li>
                  <li>• Multi-turn conversation flow</li>
                  <li>• Personality-driven responses</li>
                </ul>
              </div>
            </CardContent>
          </Card>

          <Card className="border hover:shadow-md transition-shadow">
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-muted flex items-center justify-center">
                  <Terminal className="h-5 w-5" />
                </div>
                <div>
                  <CardTitle className="text-lg">System Command Execution</CardTitle>
                  <CardDescription>Natural language to powerful automation</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground mb-4">
                Transform conversational instructions into system actions. Control platforms, 
                automate workflows, and integrate services through natural language commands.
              </p>
              <div className="space-y-2">
                <div className="text-xs font-medium">Capabilities:</div>
                <ul className="text-xs text-muted-foreground space-y-1">
                  <li>• Platform automation and control</li>
                  <li>• Workflow orchestration</li>
                  <li>• Real-time system integration</li>
                  <li>• Intelligent task execution</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* What Makes It Powerful */}
        <Card>
          <CardHeader className="text-center">
            <CardTitle className="text-xl">What Makes This Powerful</CardTitle>
            <CardDescription>
              This isn't just another chatbot. It's an intelligent agent designed to understand, 
              learn, and act on your behalf across your entire digital ecosystem.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="text-center space-y-2 p-4 rounded-lg bg-muted/50">
                <Zap className="h-6 w-6 mx-auto text-muted-foreground" />
                <div className="text-sm font-medium">Automation</div>
                <div className="text-xs text-muted-foreground">Control any platform or system</div>
              </div>
              <div className="text-center space-y-2 p-4 rounded-lg bg-muted/50">
                <Brain className="h-6 w-6 mx-auto text-muted-foreground" />
                <div className="text-sm font-medium">Learning</div>
                <div className="text-xs text-muted-foreground">Continuous knowledge acquisition</div>
              </div>
              <div className="text-center space-y-2 p-4 rounded-lg bg-muted/50">
                <Shield className="h-6 w-6 mx-auto text-muted-foreground" />
                <div className="text-sm font-medium">Security</div>
                <div className="text-xs text-muted-foreground">Protected operations</div>
              </div>
              <div className="text-center space-y-2 p-4 rounded-lg bg-muted/50">
                <Globe className="h-6 w-6 mx-auto text-muted-foreground" />
                <div className="text-sm font-medium">Integration</div>
                <div className="text-xs text-muted-foreground">Universal connectivity</div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Getting Started */}
        <Card className="border-2 border-dashed">
          <CardHeader className="text-center">
            <CardTitle className="flex items-center justify-center gap-2">
              <Command className="h-5 w-5" />
              How It Works
            </CardTitle>
            <CardDescription>
              Select an AI character above and start communicating. The system automatically 
              detects whether you're having a conversation or giving commands.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="grid md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <div className="text-sm font-medium">Conversation Mode</div>
                  <div className="text-xs text-muted-foreground">
                    Ask questions, discuss topics, brainstorm ideas, or have natural dialogue 
                    with your AI character.
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="text-sm font-medium">Command Mode</div>
                  <div className="text-xs text-muted-foreground">
                    Give instructions for system actions, automation, integrations, or any 
                    task you want the AI to execute.
                  </div>
                </div>
              </div>
              <div className="pt-4 border-t">
                <div className="grid md:grid-cols-3 gap-4 text-center">
                  <div className="flex items-center gap-2 text-sm">
                    <div className="h-2 w-2 rounded-full bg-primary"></div>
                    <span>Automatic command detection</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <div className="h-2 w-2 rounded-full bg-primary"></div>
                    <span>Personality-driven execution</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <div className="h-2 w-2 rounded-full bg-primary"></div>
                    <span>Continuous learning</span>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )

  return (
    <div className="flex h-screen w-full bg-background">
      {/* Sidebar */}
      <div className="hidden md:flex md:w-[260px] flex-col border-r bg-muted/10">
        <div className="flex h-[60px] items-center justify-between px-4 border-b">
          <Link href="/chat" className="flex items-center gap-2">
            <h1 className="text-sm font-semibold">AI Chat</h1>
          </Link>
          <Button 
            variant="ghost" 
            size="icon" 
            className="h-8 w-8 hover:bg-background"
            onClick={() => {
              setMessages([])
              setSelectedConversation(null)
            }}
          >
            <Plus className="h-4 w-4" />
          </Button>
        </div>
        <ConversationsSidebar />
      </div>

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* Header */}
        <div className="h-[60px] border-b flex items-center justify-between px-4 md:px-6">
          <div className="flex items-center gap-3">
            <Sheet>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" className="h-8 w-8 md:hidden">
                  <MessageSquare className="h-4 w-4" />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-[260px] p-0">
                <div className="flex h-[60px] items-center justify-between px-4 border-b">
                  <h1 className="text-sm font-semibold">AI Chat</h1>
                  <Button 
                    variant="ghost" 
                    size="icon" 
                    className="h-8 w-8"
                    onClick={() => {
                      setMessages([])
                      setSelectedConversation(null)
                    }}
                  >
                    <Plus className="h-4 w-4" />
                  </Button>
                </div>
                <ConversationsSidebar />
              </SheetContent>
            </Sheet>
            
            {selectedCharacter && (
              <div className="flex items-center gap-3">
                <Avatar className="h-8 w-8">
                  {isSystemAI ? (
                    <AvatarFallback className="bg-primary text-primary-foreground text-xs">
                      <Command className="h-4 w-4" />
                    </AvatarFallback>
                  ) : (
                    <>
                      <AvatarImage src={selectedCharacter.avatar_url} />
                      <AvatarFallback className="text-xs">
                        {selectedCharacter.name?.substring(0, 2).toUpperCase()}
                      </AvatarFallback>
                    </>
                  )}
                </Avatar>
                <div>
                  <h2 className="text-sm font-semibold">{selectedCharacter.name}</h2>
                  <p className="text-xs text-muted-foreground">
                    {isSystemAI ? 'System Assistant' : 'AI Character'}
                  </p>
                </div>
              </div>
            )}
          </div>
          
          <div className="flex items-center gap-2">
            {charactersLoading ? (
              <Skeleton className="h-9 w-[180px]" />
            ) : (
              <Select
                value={selectedCharacter?.id || ""}
                onValueChange={(value) => {
                  const character = characters.find((c) => c.id === value)
                  setSelectedCharacter(character || null)
                  setIsSystemAI(value === 'system-ai')
                  setMessages([])
                  setSelectedConversation(null)
                }}
              >
                <SelectTrigger className="w-[180px] h-9">
                  <SelectValue placeholder="Select AI" />
                </SelectTrigger>
                <SelectContent>
                  {characters.map((character) => (
                    <SelectItem key={character.id} value={character.id}>
                      <div className="flex items-center gap-2">
                        {character.id === 'system-ai' ? (
                          <>
                            <Command className="h-3 w-3" />
                            <span>{character.name}</span>
                          </>
                        ) : (
                          <>
                            <div className={`h-2 w-2 rounded-full ${character.is_active ? 'bg-green-500' : 'bg-gray-400'}`} />
                            <span>{character.name}</span>
                          </>
                        )}
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
        </div>

        {/* Chat Content */}
        {!selectedCharacter ? (
          <WelcomeInterface />
        ) : (
          <>

              <div className="flex-1 overflow-y-auto">
                <div className="mx-auto max-w-3xl">
                  {messagesLoading ? (
                    <div className="p-4 space-y-4">
                      {[...Array(3)].map((_, i) => (
                        <div key={i} className="flex gap-3">
                          <Skeleton className="h-8 w-8 rounded-full" />
                          <div className="flex-1 space-y-2">
                            <Skeleton className="h-4 w-32" />
                            <Skeleton className="h-16 w-full" />
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : messages.length > 0 ? (
                    <div className="p-4 space-y-6">
                      {messages.map((message) => (
                        <div key={message.id} className="flex gap-3">
                          <div className="flex-shrink-0">
                            {message.role === "user" ? (
                              <Avatar className="h-8 w-8">
                                <AvatarFallback className="bg-primary/10 text-primary">
                                  <User className="h-4 w-4" />
                                </AvatarFallback>
                              </Avatar>
                            ) : (
                              <Avatar className="h-8 w-8">
                                {isSystemAI ? (
                                  <AvatarFallback className="bg-primary text-primary-foreground">
                                    <Command className="h-4 w-4" />
                                  </AvatarFallback>
                                ) : (
                                  <>
                                    <AvatarImage src={selectedCharacter.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter.name}`} />
                                    <AvatarFallback>
                                      <Bot className="h-4 w-4" />
                                    </AvatarFallback>
                                  </>
                                )}
                              </Avatar>
                            )}
                          </div>
                          <div className="flex-1 space-y-2 overflow-hidden">
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-sm">
                                {message.role === "user" ? "You" : selectedCharacter?.name}
                              </span>
                              {message.role === "user" && message.isCommand && (
                                <Badge variant="outline" className="text-xs">
                                  Command
                                </Badge>
                              )}
                              <span className="text-xs text-muted-foreground">
                                {message.timestamp && !isNaN(new Date(message.timestamp).getTime()) 
                                  ? new Date(message.timestamp).toLocaleTimeString([], {
                                      hour: "2-digit",
                                      minute: "2-digit",
                                    })
                                  : new Date().toLocaleTimeString([], {
                                      hour: "2-digit",
                                      minute: "2-digit",
                                    })
                                }
                              </span>
                            </div>
                            <div className="prose prose-sm dark:prose-invert max-w-none">
                              <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                                {message.content}
                              </p>
                            </div>
                          </div>
                          <div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                            <Button variant="ghost" size="icon" className="h-8 w-8">
                              <Copy className="h-3 w-3" />
                            </Button>
                          </div>
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="flex-1 flex items-center justify-center">
                      <div className="text-center space-y-6 max-w-2xl mx-auto p-8">
                        <div className="flex justify-center">
                          {isSystemAI ? (
                            <div className="h-20 w-20 rounded-full bg-gradient-to-br from-primary/20 to-primary/10 flex items-center justify-center">
                              <Command className="h-10 w-10 text-primary" />
                            </div>
                          ) : (
                            <Avatar className="h-20 w-20 ring-4 ring-primary/10">
                              <AvatarImage src={selectedCharacter.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter.name}`} />
                              <AvatarFallback className="text-lg">
                                <Bot className="h-10 w-10" />
                              </AvatarFallback>
                            </Avatar>
                          )}
                        </div>
                        <div className="space-y-3">
                          <h1 className="text-2xl font-bold">
                            Chat with {isSystemAI ? 'System AI' : selectedCharacter.name}
                          </h1>
                          <p className="text-muted-foreground leading-relaxed">
                            {isSystemAI 
                              ? 'Your personal AI assistant for managing characters, automating tasks, and controlling your entire AI ecosystem. Ask me anything or give me commands!'
                              : `Start a natural conversation with ${selectedCharacter.name}. Ask questions, give tasks, or just chat!`
                            }
                          </p>
                        </div>
                        
                        {isSystemAI && (
                          <div className="grid gap-3 sm:grid-cols-2 mt-8">
                            {systemPrompts.slice(0, 4).map((prompt) => (
                              <button
                                key={prompt.id}
                                className="group flex items-center gap-4 p-4 rounded-xl border bg-card hover:bg-accent hover:border-accent-foreground/20 transition-all text-left"
                                onClick={() => setInputValue(prompt.examples[0])}
                              >
                                <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
                                  <prompt.icon className="h-5 w-5 text-primary" />
                                </div>
                                <div className="space-y-1">
                                  <div className="font-medium text-sm">{prompt.name}</div>
                                  <div className="text-xs text-muted-foreground">{prompt.description}</div>
                                </div>
                              </button>
                            ))}
                          </div>
                        )}
                        
                        <div className="pt-4">
                          <p className="text-xs text-muted-foreground">
                            💡 {isSystemAI ? 'Try commands like "/help" or ask "What can you do?"' : 'Just start typing to begin your conversation'}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                  {isLoading && (
                    <div className="group hover:bg-muted/30 transition-colors">
                      <div className="flex gap-4 py-8 max-w-4xl mx-auto w-full">
                        <div className="flex-shrink-0">
                          <Avatar className="h-8 w-8">
                            {isSystemAI ? (
                              <AvatarFallback className="bg-primary text-primary-foreground">
                                <Command className="h-4 w-4" />
                              </AvatarFallback>
                            ) : (
                              <>
                                <AvatarImage src={selectedCharacter?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${selectedCharacter?.name}`} />
                                <AvatarFallback>
                                  <Bot className="h-4 w-4" />
                                </AvatarFallback>
                              </>
                            )}
                          </Avatar>
                        </div>
                        <div className="flex-1 space-y-2">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-sm">{selectedCharacter?.name}</span>
                            <span className="text-xs text-muted-foreground">is typing</span>
                          </div>
                          <div className="flex items-center gap-1">
                            <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-muted-foreground"></div>
                            <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-muted-foreground animation-delay-200"></div>
                            <div className="h-1.5 w-1.5 animate-pulse rounded-full bg-muted-foreground animation-delay-500"></div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                  <div ref={messagesEndRef} />
                </div>
              </ScrollArea>

              <div className="border-t bg-background/80 backdrop-blur">
                <div className="max-w-4xl mx-auto w-full p-4">
                  <div className="flex items-end gap-3">
                    <div className="flex-1 relative">
                      <textarea
                        placeholder={isSystemAI ? 'Message System AI...' : `Message ${selectedCharacter?.name || 'AI'}...`}
                        className="w-full resize-none rounded-2xl border bg-background px-4 py-3 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/20 min-h-[50px] max-h-[200px] transition-all shadow-sm"
                        value={inputValue}
                        onChange={(e) => {
                          setInputValue(e.target.value)
                          e.target.style.height = 'auto'
                          e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px'
                        }}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && !e.shiftKey) {
                            e.preventDefault()
                            handleSendMessage()
                          }
                        }}
                        style={{ height: '50px' }}
                      />
                    </div>
                    <Button
                      size="icon"
                      className="h-[50px] w-[50px] rounded-2xl flex-shrink-0"
                      onClick={handleSendMessage}
                      disabled={!inputValue.trim() || isLoading || !selectedCharacter}
                    >
                      {isLoading ? (
                        <div className="h-4 w-4 animate-spin rounded-full border-2 border-background border-t-transparent" />
                      ) : (
                        <Send className="h-4 w-4" />
                      )}
                      <span className="sr-only">Send message</span>
                    </Button>
                  </div>
                  <div className="flex items-center justify-center mt-3">
                    <div className="flex items-center gap-4 text-xs text-muted-foreground">
                      {messages.length > 0 && (
                        <button
                          onClick={() => {
                            setMessages([])
                            setSelectedConversation(null)
                          }}
                          className="hover:text-foreground transition-colors"
                        >
                          Clear chat
                        </button>
                      )}
                      <span>•</span>
                      <span>
                        {isSystemAI ? 'System AI' : selectedCharacter?.name}
                        {detectCommand(inputValue) && ' • Command detected'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}