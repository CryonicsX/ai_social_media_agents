"use client"

import { useState } from "react"
import {
  Activity,
  AlertCircle,
  Calendar,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Database,
  FileText,
  Filter,
  MoreHorizontal,
  RefreshCw,
  Search,
  Settings,
  Trash2,
  User,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react"
import Link from "next/link"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { DashboardHeader } from "@/components/dashboard-header"
import { useWebSocket } from "@/contexts/websocket-context"
import { cn } from "@/lib/utils"

const formatTimeAgo = (timestamp: string) => {
  const now = new Date()
  const time = new Date(timestamp)
  const diff = now.getTime() - time.getTime()
  
  if (diff < 60000) return 'just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`
  return time.toLocaleDateString()
}

// Format field name to be user-friendly
const formatFieldName = (key: string) => {
  return key
    .replace(/_/g, ' ')
    .replace(/([A-Z])/g, ' $1')
    .trim()
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ')
}

// Format field value based on type
const formatFieldValue = (value: any): string => {
  if (value === null || value === undefined) return 'N/A'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value === 'number') return value.toLocaleString()
  if (typeof value === 'string') {
    // Check if it's a date string
    if (/^\d{4}-\d{2}-\d{2}/.test(value)) {
      const date = new Date(value)
      if (!isNaN(date.getTime())) {
        return date.toLocaleString()
      }
    }
    return value
  }
  if (Array.isArray(value)) return `${value.length} items`
  if (typeof value === 'object') return `${Object.keys(value).length} properties`
  return String(value)
}

// Get event status
const getEventStatus = (eventType: string) => {
  const type = eventType.toLowerCase()
  
  if (type.includes('error') || type.includes('fail')) {
    return { status: 'error', variant: 'destructive' as const }
  }
  if (type.includes('warning') || type.includes('alert')) {
    return { status: 'warning', variant: 'secondary' as const }
  }
  return { status: 'success', variant: 'outline' as const }
}

// Parse event data into organized sections
const parseEventData = (data: any) => {
  if (!data || typeof data !== 'object') {
    return []
  }
  
  return Object.entries(data).map(([key, value]) => ({
    key,
    value,
    displayKey: formatFieldName(key),
    displayValue: formatFieldValue(value),
    rawValue: value
  }))
}

export default function CharacterMonitoringPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [selectedEventType, setSelectedEventType] = useState<string>("all")
  const [selectedTimeframe, setSelectedTimeframe] = useState<string>("today")
  const [expandedEvents, setExpandedEvents] = useState<Set<string>>(new Set())
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [viewMode, setViewMode] = useState<"feed" | "grouped">("feed")
  
  const { 
    events, 
    characters, 
    connectionStatus, 
    clearAllEvents, 
    reconnectCharacter, 
    isConnected, 
    connectedCount 
  } = useWebSocket()

  const getCharacter = (characterId: string) => {
    return characters.find(c => c.id === characterId)
  }

  // Filter events
  const filteredEvents = events.filter(
    (event) => {
      const character = getCharacter(event.character_id)
      return (
        (character?.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
          event.event_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
          JSON.stringify(event.event_data).toLowerCase().includes(searchQuery.toLowerCase())) &&
        (selectedCharacter === "all" || event.character_id === selectedCharacter) &&
        (selectedEventType === "all" || event.event_type === selectedEventType) &&
        (selectedTimeframe === "all" ||
          (selectedTimeframe === "today" && new Date(event.timestamp).toDateString() === new Date().toDateString()) ||
          (selectedTimeframe === "week" && new Date(event.timestamp) >= new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)) ||
          (selectedTimeframe === "month" &&
            new Date(event.timestamp) >= new Date(Date.now() - 30 * 24 * 60 * 60 * 1000)))
      )
    }
  )

  // Group events by time period for grouped view
  const groupEventsByTime = () => {
    const groups: { [key: string]: typeof events } = {}
    
    filteredEvents.forEach(event => {
      const date = new Date(event.timestamp)
      const today = new Date()
      const yesterday = new Date(today)
      yesterday.setDate(yesterday.getDate() - 1)
      
      let groupKey: string
      if (date.toDateString() === today.toDateString()) {
        groupKey = 'Today'
      } else if (date.toDateString() === yesterday.toDateString()) {
        groupKey = 'Yesterday'
      } else {
        groupKey = date.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })
      }
      
      if (!groups[groupKey]) {
        groups[groupKey] = []
      }
      groups[groupKey].push(event)
    })
    
    return groups
  }

  const handleRefresh = () => {
    setIsRefreshing(true)
    setTimeout(() => {
      setIsRefreshing(false)
    }, 1000)
  }

  const handleClearAllEvents = async () => {
    setIsRefreshing(true)
    try {
      await clearAllEvents()
    } finally {
      setIsRefreshing(false)
    }
  }

  const toggleEventExpansion = (eventId: string) => {
    const newExpanded = new Set(expandedEvents)
    if (newExpanded.has(eventId)) {
      newExpanded.delete(eventId)
    } else {
      newExpanded.add(eventId)
    }
    setExpandedEvents(newExpanded)
  }

  const getEventTypeOptions = () => {
    const types = [...new Set(events.map(event => event.event_type))]
    return types
  }

  // Calculate stats
  const stats = {
    totalEvents: filteredEvents.length,
    errorCount: filteredEvents.filter(e => e.event_type.includes('error') || e.event_type.includes('failed')).length,
    warningCount: filteredEvents.filter(e => e.event_type.includes('warning')).length,
    successCount: filteredEvents.filter(e => !e.event_type.includes('error') && !e.event_type.includes('failed') && !e.event_type.includes('warning')).length,
  }

  // Character activity data
  const characterActivity = characters.map(character => {
    const characterEvents = events.filter(event => event.character_id === character.id)
    const totalEvents = characterEvents.length
    const errorEvents = characterEvents.filter(event => 
      event.event_type.includes('error') || event.event_type.includes('failed')
    ).length
    const successRate = totalEvents > 0 ? Math.round(((totalEvents - errorEvents) / totalEvents) * 100) : 100
    const lastActive = characterEvents.length > 0 ? characterEvents[0].timestamp : null
    const connectionState = connectionStatus.get(character.id) || 'disconnected'
    
    // Get recent event types
    const recentEventTypes = [...new Set(characterEvents.slice(0, 5).map(e => e.event_type))]
    
    return {
      ...character,
      totalEvents,
      successRate,
      lastActive,
      connectionStatus: connectionState,
      recentEventTypes
    }
  })

  if (characters.length === 0) {
    return (
      <div className="flex flex-col w-full min-h-[100dvh]">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Behavior", href: "/behavior" },
            { title: "Monitoring" }
          ]}
        />
        <div className="flex-1 p-3 md:p-6 flex items-center justify-center">
          <div className="text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4" />
            <p>Loading characters and establishing connections...</p>
          </div>
        </div>
      </div>
    )
  }

  const EventCard = ({ event }: { event: any }) => {
    const isExpanded = expandedEvents.has(event.id)
    const character = getCharacter(event.character_id)
    const eventStatus = getEventStatus(event.event_type)
    const eventFields = parseEventData(event.event_data)
    
    // Get primary message from event data with better fallbacks
    const getPrimaryMessage = () => {
      // Try to find a meaningful message in the event data
      const messageField = eventFields.find(field => 
        ['message', 'content', 'text', 'description', 'error', 'status', 'action'].includes(field.key.toLowerCase())
      )
      
      if (messageField?.rawValue) {
        if (typeof messageField.rawValue === 'string') {
          return messageField.rawValue
        }
        if (typeof messageField.rawValue === 'object' && messageField.rawValue.message) {
          return messageField.rawValue.message
        }
      }
      
      // If no specific message field, try to create a meaningful description from event type
      const eventType = event.event_type.toLowerCase()
      if (eventType.includes('message') || eventType.includes('tweet') || eventType.includes('post')) {
        return `${character?.name} sent a message`
      }
      if (eventType.includes('error') || eventType.includes('fail')) {
        return `An error occurred during ${event.event_type.replace(/_/g, ' ').toLowerCase()}`
      }
      if (eventType.includes('connect') || eventType.includes('websocket')) {
        return `Connection event: ${event.event_type.replace(/_/g, ' ').toLowerCase()}`
      }
      if (eventType.includes('start') || eventType.includes('init')) {
        return `${character?.name} started ${event.event_type.replace(/_/g, ' ').toLowerCase()}`
      }
      if (eventType.includes('complete') || eventType.includes('finish')) {
        return `${character?.name} completed ${event.event_type.replace(/_/g, ' ').toLowerCase()}`
      }
      
      // Show the first available field value as fallback
      if (eventFields.length > 0) {
        const firstField = eventFields[0]
        if (typeof firstField.rawValue === 'string' && firstField.rawValue.length < 100) {
          return `${firstField.displayKey}: ${firstField.rawValue}`
        }
        if (typeof firstField.rawValue === 'boolean') {
          return `${firstField.displayKey}: ${firstField.rawValue ? 'Yes' : 'No'}`
        }
        if (typeof firstField.rawValue === 'number') {
          return `${firstField.displayKey}: ${firstField.rawValue}`
        }
      }
      
      // Final fallback - event type description
      return `Event: ${event.event_type.replace(/_/g, ' ')}`
    }
    
    const primaryMessage = getPrimaryMessage()
    
    return (
      <Card className={cn("transition-all duration-200 hover:shadow-sm", isExpanded && "shadow-md")}>
        <CardContent className="p-0">
          {/* Header */}
          <div className="p-4 border-b bg-muted/20">
            <div className="flex items-start gap-3">
              {/* Avatar */}
              <Avatar className="h-10 w-10">
                <AvatarImage
                  src={character?.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character?.name}`}
                  alt={character?.name}
                />
                <AvatarFallback>{character?.name.substring(0, 2).toUpperCase()}</AvatarFallback>
              </Avatar>
              
              {/* Main Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    {/* Character and Time */}
                    <div className="flex items-center gap-2 mb-2">
                      <span className="font-medium">{character?.name}</span>
                      <span className="text-xs text-muted-foreground">•</span>
                      <span className="text-xs text-muted-foreground">{formatTimeAgo(event.timestamp)}</span>
                    </div>
                    
                    {/* Event Type and Status */}
                    <div className="flex items-center gap-2 mb-2">
                      <Badge variant="outline" className="font-mono text-xs">
                        {event.event_type}
                      </Badge>
                      <Badge variant={eventStatus.variant} className="text-xs">
                        {eventStatus.status}
                      </Badge>
                    </div>
                    
                    {/* Primary Message */}
                    <p className="text-sm line-clamp-2 mt-1">
                      {primaryMessage}
                    </p>
                    
                    {/* Quick Preview of Key Data */}
                    {eventFields.length > 0 && (
                      <div className="flex items-center gap-3 mt-2 text-xs text-muted-foreground">
                        {eventFields.slice(0, 2).map((field, idx) => (
                          <span key={idx} className="flex items-center gap-1">
                            <span className="font-medium">{field.displayKey}:</span>
                            <span>{field.displayValue}</span>
                          </span>
                        ))}
                        {eventFields.length > 2 && (
                          <span>+{eventFields.length - 2} more</span>
                        )}
                      </div>
                    )}
                  </div>
                  
                  {/* Expand Button */}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-8 w-8 p-0"
                    onClick={() => toggleEventExpansion(event.id)}
                  >
                    <ChevronDown className={cn(
                      "h-4 w-4 transition-transform duration-200",
                      isExpanded && "rotate-180"
                    )} />
                  </Button>
                </div>
              </div>
            </div>
          </div>
          
          {/* Expanded Details */}
          <Collapsible open={isExpanded}>
            <CollapsibleContent>
              <div className="p-4 space-y-4">
                {/* Event Information */}
                <div>
                  <div className="flex items-center gap-2 mb-3">
                    <Database className="h-4 w-4" />
                    <h4 className="text-sm font-medium">Event Information</h4>
                  </div>
                  
                  <div className="space-y-3">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-muted-foreground">Event ID</label>
                        <p className="text-sm font-mono bg-muted/50 px-2 py-1 rounded">{event.id}</p>
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-muted-foreground">Character ID</label>
                        <p className="text-sm font-mono bg-muted/50 px-2 py-1 rounded">{event.character_id}</p>
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-muted-foreground">Event Type</label>
                        <p className="text-sm font-mono bg-muted/50 px-2 py-1 rounded">{event.event_type}</p>
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-medium text-muted-foreground">Timestamp</label>
                        <p className="text-sm bg-muted/50 px-2 py-1 rounded">{new Date(event.timestamp).toLocaleString()}</p>
                      </div>
                    </div>
                  </div>
                </div>
                
                {/* Event Data */}
                {eventFields.length > 0 && (
                  <div>
                    <div className="flex items-center gap-2 mb-3">
                      <FileText className="h-4 w-4" />
                      <h4 className="text-sm font-medium">Event Data</h4>
                    </div>
                    
                    <div className="space-y-2">
                      {eventFields.map((field, idx) => (
                        <div key={idx} className="grid grid-cols-1 md:grid-cols-3 gap-2 p-3 rounded-lg border bg-card">
                          <div>
                            <label className="text-xs font-medium text-muted-foreground">Field</label>
                            <p className="text-sm font-mono">{field.key}</p>
                          </div>
                          <div>
                            <label className="text-xs font-medium text-muted-foreground">Display Name</label>
                            <p className="text-sm">{field.displayKey}</p>
                          </div>
                          <div>
                            <label className="text-xs font-medium text-muted-foreground">Value</label>
                            {typeof field.rawValue === 'object' && field.rawValue !== null ? (
                              <Collapsible>
                                <CollapsibleTrigger asChild>
                                  <Button variant="ghost" size="sm" className="h-auto p-0 justify-start">
                                    <ChevronRight className="h-3 w-3 mr-1" />
                                    <span className="text-sm">{field.displayValue}</span>
                                  </Button>
                                </CollapsibleTrigger>
                                <CollapsibleContent className="mt-2">
                                  <pre className="text-xs bg-muted p-2 rounded overflow-auto max-h-40">
                                    {JSON.stringify(field.rawValue, null, 2)}
                                  </pre>
                                </CollapsibleContent>
                              </Collapsible>
                            ) : (
                              <p className="text-sm break-words">{field.displayValue}</p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                
                {/* Raw JSON Data */}
                <div>
                  <Collapsible>
                    <CollapsibleTrigger asChild>
                      <Button variant="ghost" size="sm" className="w-full justify-between">
                        <span className="flex items-center gap-2">
                          <Settings className="h-4 w-4" />
                          Raw JSON Data
                        </span>
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </CollapsibleTrigger>
                    <CollapsibleContent className="mt-2">
                      <div className="rounded-lg border bg-muted/50 p-3">
                        <pre className="text-xs overflow-auto max-h-60">
                          {JSON.stringify(event.event_data, null, 2)}
                        </pre>
                      </div>
                    </CollapsibleContent>
                  </Collapsible>
                </div>
                
                {/* Actions */}
                <div className="flex items-center justify-between pt-2 border-t">
                  <Button variant="outline" size="sm" asChild>
                    <Link href={`/characters/${event.character_id}`}>
                      <User className="h-4 w-4 mr-2" />
                      View Character
                    </Link>
                  </Button>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <Clock className="h-3 w-3" />
                    {new Date(event.timestamp).toLocaleString()}
                  </div>
                </div>
              </div>
            </CollapsibleContent>
          </Collapsible>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="flex flex-col w-full min-h-[100dvh]">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Behavior", href: "/behavior" },
          { title: "Monitoring" }
        ]}
      >
        <div className="flex items-center gap-1 text-xs text-muted-foreground hidden sm:flex">
          {isConnected ? (
            <><Wifi className="h-3 w-3 text-green-500" /> Connected ({connectedCount})</>
          ) : (
            <><WifiOff className="h-3 w-3 text-red-500" /> Disconnected</>
          )}
        </div>
        <div className="flex items-center gap-1">
          <Button variant="outline" size="sm" onClick={handleClearAllEvents}>
            <Trash2 className="h-4 w-4" />
            <span className="hidden sm:inline ml-1">Clear</span>
          </Button>
          <Button variant="outline" size="sm" onClick={handleRefresh} disabled={isRefreshing}>
            <RefreshCw className={`h-4 w-4 ${isRefreshing ? "animate-spin" : ""}`} />
            <span className="hidden sm:inline ml-1">Refresh</span>
          </Button>
        </div>
      </DashboardHeader>

      <div className="flex-1 p-3 md:p-6 overflow-auto">
        <div className="mx-auto max-w-6xl space-y-4">
          
          {/* Stats Overview */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Total</p>
                    <p className="text-2xl font-semibold">{stats.totalEvents}</p>
                  </div>
                  <Activity className="h-6 w-6 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Success</p>
                    <p className="text-2xl font-semibold">{stats.successCount}</p>
                  </div>
                  <CheckCircle2 className="h-6 w-6 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Warnings</p>
                    <p className="text-2xl font-semibold">{stats.warningCount}</p>
                  </div>
                  <AlertCircle className="h-6 w-6 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Errors</p>
                    <p className="text-2xl font-semibold">{stats.errorCount}</p>
                  </div>
                  <AlertCircle className="h-6 w-6 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>
          </div>

          <Tabs defaultValue="events">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="events">Event Monitor</TabsTrigger>
              <TabsTrigger value="characters">Character Status</TabsTrigger>
            </TabsList>

            <TabsContent value="events" className="space-y-4 mt-4">
              {/* Filters */}
              <Card>
                <CardContent className="p-4">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-medium">Filters</h3>
                      <div className="flex items-center gap-2">
                        <Button
                          variant={viewMode === "feed" ? "default" : "ghost"}
                          size="sm"
                          onClick={() => setViewMode("feed")}
                        >
                          <Zap className="h-4 w-4 mr-1" />
                          Live Feed
                        </Button>
                        <Button
                          variant={viewMode === "grouped" ? "default" : "ghost"}
                          size="sm"
                          onClick={() => setViewMode("grouped")}
                        >
                          <Calendar className="h-4 w-4 mr-1" />
                          Timeline
                        </Button>
                      </div>
                    </div>
                    
                    <div className="relative">
                      <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                      <Input
                        placeholder="Search events..."
                        className="pl-9"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                      />
                    </div>
                    
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                        <SelectTrigger>
                          <SelectValue placeholder="All Characters" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Characters</SelectItem>
                          {characters.map(character => (
                            <SelectItem key={character.id} value={character.id}>
                              {character.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      
                      <Select value={selectedEventType} onValueChange={setSelectedEventType}>
                        <SelectTrigger>
                          <SelectValue placeholder="All Events" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Events</SelectItem>
                          {getEventTypeOptions().map(type => (
                            <SelectItem key={type} value={type}>
                              {type.replace(/_/g, ' ')}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      
                      <Select value={selectedTimeframe} onValueChange={setSelectedTimeframe}>
                        <SelectTrigger>
                          <SelectValue placeholder="Timeframe" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="today">Today</SelectItem>
                          <SelectItem value="week">This Week</SelectItem>
                          <SelectItem value="month">This Month</SelectItem>
                          <SelectItem value="all">All Time</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Events Display */}
              {viewMode === "feed" ? (
                <div className="space-y-3">
                  {filteredEvents.length === 0 ? (
                    <Card>
                      <CardContent className="p-12 text-center">
                        <Activity className="h-8 w-8 mx-auto mb-3 text-muted-foreground" />
                        <p className="text-muted-foreground">No events found</p>
                        <p className="text-sm text-muted-foreground mt-1">
                          Events will appear here as your characters interact
                        </p>
                      </CardContent>
                    </Card>
                  ) : (
                    filteredEvents.map(event => (
                      <EventCard key={event.id} event={event} />
                    ))
                  )}
                </div>
              ) : (
                <div className="space-y-6">
                  {Object.entries(groupEventsByTime()).map(([groupName, groupEvents]) => (
                    <div key={groupName}>
                      <div className="flex items-center gap-2 mb-3">
                        <h3 className="font-medium">{groupName}</h3>
                        <Separator className="flex-1" />
                        <span className="text-sm text-muted-foreground">
                          {groupEvents.length} events
                        </span>
                      </div>
                      <div className="space-y-3">
                        {groupEvents.map(event => (
                          <EventCard key={event.id} event={event} />
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </TabsContent>

            <TabsContent value="characters" className="mt-4">
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {characterActivity.map((character) => (
                  <Card key={character.id} className="hover:shadow-md transition-shadow">
                    <CardHeader className="pb-4">
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-3">
                          <Avatar className="h-12 w-12">
                            <AvatarImage
                              src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`}
                              alt={character.name}
                            />
                            <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                          </Avatar>
                          <div>
                            <CardTitle className="text-lg">{character.name}</CardTitle>
                            <div className="flex items-center gap-2 mt-1">
                              {character.connectionStatus === 'connected' ? (
                                <>
                                  <Wifi className="h-3 w-3" />
                                  <span className="text-xs text-muted-foreground">Connected</span>
                                </>
                              ) : character.connectionStatus === 'connecting' ? (
                                <>
                                  <RefreshCw className="h-3 w-3 animate-spin" />
                                  <span className="text-xs text-muted-foreground">Connecting</span>
                                </>
                              ) : (
                                <>
                                  <WifiOff className="h-3 w-3" />
                                  <span className="text-xs text-muted-foreground">Disconnected</span>
                                </>
                              )}
                            </div>
                          </div>
                        </div>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon" className="h-8 w-8">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem asChild>
                              <Link href={`/characters/${character.id}`}>
                                View Character
                              </Link>
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => setSelectedCharacter(character.id)}>
                              Filter Events
                            </DropdownMenuItem>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem onClick={() => reconnectCharacter(character.id)}>
                              Reconnect
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </CardHeader>
                    
                    <CardContent className="space-y-4">
                      {/* Statistics Grid */}
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-1">
                          <p className="text-sm text-muted-foreground">Total Events</p>
                          <p className="text-2xl font-semibold">{character.totalEvents}</p>
                        </div>
                        <div className="space-y-1">
                          <p className="text-sm text-muted-foreground">Success Rate</p>
                          <p className="text-2xl font-semibold">{character.successRate}%</p>
                        </div>
                      </div>
                      
                      {/* Performance */}
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-muted-foreground">Performance</span>
                          <span className="text-sm font-medium">{character.successRate}%</span>
                        </div>
                        <Progress value={character.successRate} className="h-2" />
                      </div>
                      
                      {/* Recent Events */}
                      {character.recentEventTypes.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-sm text-muted-foreground">Recent Events</p>
                          <div className="flex flex-wrap gap-1">
                            {character.recentEventTypes.slice(0, 3).map((type, idx) => (
                              <Badge key={idx} variant="outline" className="text-xs font-mono">
                                {type.replace(/_/g, ' ')}
                              </Badge>
                            ))}
                            {character.recentEventTypes.length > 3 && (
                              <Badge variant="secondary" className="text-xs">
                                +{character.recentEventTypes.length - 3}
                              </Badge>
                            )}
                          </div>
                        </div>
                      )}
                      
                      {/* Last Active */}
                      {character.lastActive && (
                        <div className="pt-3 border-t">
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Last Active</span>
                            <span>{formatTimeAgo(character.lastActive)}</span>
                          </div>
                        </div>
                      )}
                      
                      {/* Actions */}
                      <div className="pt-2">
                        <div className="grid grid-cols-2 gap-2">
                          <Button 
                            variant="outline" 
                            size="sm"
                            onClick={() => setSelectedCharacter(character.id)}
                          >
                            View Events
                          </Button>
                          <Button variant="outline" size="sm" asChild>
                            <Link href={`/characters/${character.id}`}>
                              Details
                            </Link>
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}