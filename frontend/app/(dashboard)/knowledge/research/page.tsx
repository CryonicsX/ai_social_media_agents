"use client"

import { useState } from "react"
import {
  ArrowLeft,
  Calendar,
  ChevronDown,
  Clock,
  Download,
  ExternalLink,
  Eye,
  Filter,
  MoreHorizontal,
  Search,
  Trash2,
} from "lucide-react"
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
import { DashboardHeader } from "@/components/dashboard-header"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

// Mock data for research history
const researchHistory = [
  {
    id: "research-1",
    character: {
      id: "char-1",
      name: "Alex Tech",
      avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Alex Tech",
    },
    query: "Latest developments in large language models",
    source: "Web Search",
    timestamp: "2023-06-15T10:30:00Z",
    status: "completed",
    results: 12,
    duration: 45, // seconds
  },
  {
    id: "research-2",
    character: {
      id: "char-1",
      name: "Alex Tech",
      avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Alex Tech",
    },
    query: "Ethical considerations in AI development",
    source: "Academic Database",
    timestamp: "2023-06-14T14:15:00Z",
    status: "completed",
    results: 8,
    duration: 120, // seconds
  },
  {
    id: "research-3",
    character: {
      id: "char-2",
      name: "Maya Johnson",
      avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Maya Johnson",
    },
    query: "Digital art techniques using AI",
    source: "Web Search",
    timestamp: "2023-06-13T16:45:00Z",
    status: "completed",
    results: 15,
    duration: 60, // seconds
  },
  {
    id: "research-4",
    character: {
      id: "char-3",
      name: "David Kim",
      avatar: "https://api.dicebear.com/7.x/personas/svg?seed=David Kim",
    },
    query: "Advanced workout routines for muscle building",
    source: "Knowledge Base",
    timestamp: "2023-06-12T09:20:00Z",
    status: "completed",
    results: 6,
    duration: 30, // seconds
  },
  {
    id: "research-5",
    character: {
      id: "char-2",
      name: "Maya Johnson",
      avatar: "https://api.dicebear.com/7.x/personas/svg?seed=Maya Johnson",
    },
    query: "Color theory in digital illustrations",
    source: "Web Search",
    timestamp: "2023-06-11T13:10:00Z",
    status: "completed",
    results: 10,
    duration: 55, // seconds
  },
]

// Mock data for research results
const researchResults = [
  {
    id: "result-1",
    title: "The Evolution of Large Language Models in 2023",
    source: "AI Research Journal",
    url: "https://example.com/ai-research/llm-evolution",
    snippet:
      "Recent developments in large language models have shown significant improvements in reasoning capabilities and factual accuracy...",
    timestamp: "2023-06-15T10:32:00Z",
    relevance: 0.95,
  },
  {
    id: "result-2",
    title: "Ethical Frameworks for Responsible AI Development",
    source: "Ethics in Technology",
    url: "https://example.com/ethics/ai-frameworks",
    snippet:
      "This paper proposes a comprehensive framework for addressing ethical considerations in the development and deployment of AI systems...",
    timestamp: "2023-06-15T10:35:00Z",
    relevance: 0.88,
  },
  {
    id: "result-3",
    title: "Bias Mitigation Techniques in Language Models",
    source: "Conference on AI Ethics",
    url: "https://example.com/conference/bias-mitigation",
    snippet:
      "We present a novel approach to detecting and mitigating various forms of bias in large language models through adversarial training...",
    timestamp: "2023-06-15T10:38:00Z",
    relevance: 0.82,
  },
]

export default function ResearchHistoryPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedCharacter, setSelectedCharacter] = useState<string>("all")
  const [selectedSource, setSelectedSource] = useState<string>("all")
  const [selectedTimeframe, setSelectedTimeframe] = useState<string>("all")
  const [activeTab, setActiveTab] = useState("list")
  const [selectedResearch, setSelectedResearch] = useState<string | null>(null)

  // Filter research history based on search query and filters
  const filteredResearch = researchHistory.filter(
    (research) =>
      (research.query.toLowerCase().includes(searchQuery.toLowerCase()) ||
        research.character.name.toLowerCase().includes(searchQuery.toLowerCase())) &&
      (selectedCharacter === "all" || research.character.id === selectedCharacter) &&
      (selectedSource === "all" || research.source === selectedSource) &&
      (selectedTimeframe === "all" ||
        (selectedTimeframe === "today" && new Date(research.timestamp).toDateString() === new Date().toDateString()) ||
        (selectedTimeframe === "week" &&
          new Date(research.timestamp) >= new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)) ||
        (selectedTimeframe === "month" &&
          new Date(research.timestamp) >= new Date(Date.now() - 30 * 24 * 60 * 60 * 1000))),
  )

  const handleViewResults = (researchId: string) => {
    setSelectedResearch(researchId)
    setActiveTab("results")
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Knowledge", href: "/knowledge" },
          { title: "Research History" }
        ]}
      >
        <Button variant="outline" size="sm" className="h-8 gap-1">
          <Download className="h-4 w-4" />
          <span>Export History</span>
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">

          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <div className="flex flex-col gap-4 md:flex-row md:items-center">
              <TabsList>
                <TabsTrigger value="list">Research List</TabsTrigger>
                <TabsTrigger value="results" disabled={!selectedResearch}>
                  Research Results
                </TabsTrigger>
              </TabsList>
              <div className="flex flex-1 flex-col gap-2 md:flex-row">
                <div className="relative flex-1">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    placeholder="Search research..."
                    className="pl-8"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
                <div className="flex gap-2">
                  <Select value={selectedCharacter} onValueChange={setSelectedCharacter}>
                    <SelectTrigger className="w-full md:w-[180px]">
                      <SelectValue placeholder="All Characters" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Characters</SelectItem>
                      <SelectItem value="char-1">Alex Tech</SelectItem>
                      <SelectItem value="char-2">Maya Johnson</SelectItem>
                      <SelectItem value="char-3">David Kim</SelectItem>
                    </SelectContent>
                  </Select>
                  <Select value={selectedSource} onValueChange={setSelectedSource}>
                    <SelectTrigger className="w-full md:w-[180px]">
                      <SelectValue placeholder="All Sources" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Sources</SelectItem>
                      <SelectItem value="Web Search">Web Search</SelectItem>
                      <SelectItem value="Academic Database">Academic Database</SelectItem>
                      <SelectItem value="Knowledge Base">Knowledge Base</SelectItem>
                    </SelectContent>
                  </Select>
                  <Select value={selectedTimeframe} onValueChange={setSelectedTimeframe}>
                    <SelectTrigger className="w-full md:w-[150px]">
                      <SelectValue placeholder="All Time" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Time</SelectItem>
                      <SelectItem value="today">Today</SelectItem>
                      <SelectItem value="week">This Week</SelectItem>
                      <SelectItem value="month">This Month</SelectItem>
                    </SelectContent>
                  </Select>
                  <Button variant="outline" size="sm" className="h-9 gap-1">
                    <Filter className="h-4 w-4" />
                    <span>Filter</span>
                  </Button>
                </div>
              </div>
            </div>

            <TabsContent value="list" className="mt-6">
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle>Research History</CardTitle>
                  <CardDescription>
                    {filteredResearch.length} research {filteredResearch.length === 1 ? "entry" : "entries"} found
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="rounded-md border">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Character</TableHead>
                          <TableHead>Query</TableHead>
                          <TableHead>Source</TableHead>
                          <TableHead>Date</TableHead>
                          <TableHead>Results</TableHead>
                          <TableHead>Duration</TableHead>
                          <TableHead className="text-right">Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {filteredResearch.length === 0 ? (
                          <TableRow>
                            <TableCell colSpan={7} className="h-24 text-center">
                              No research history found.
                            </TableCell>
                          </TableRow>
                        ) : (
                          filteredResearch.map((research) => (
                            <TableRow key={research.id}>
                              <TableCell>
                                <div className="flex items-center gap-2">
                                  <Avatar className="h-8 w-8">
                                    <AvatarImage
                                      src={research.character.avatar || "/placeholder.svg"}
                                      alt={research.character.name}
                                    />
                                    <AvatarFallback>
                                      {research.character.name.substring(0, 2).toUpperCase()}
                                    </AvatarFallback>
                                  </Avatar>
                                  <span className="font-medium">{research.character.name}</span>
                                </div>
                              </TableCell>
                              <TableCell className="max-w-[200px] truncate">{research.query}</TableCell>
                              <TableCell>
                                <Badge variant="outline">{research.source}</Badge>
                              </TableCell>
                              <TableCell>
                                {new Date(research.timestamp).toLocaleDateString()} at{" "}
                                {new Date(research.timestamp).toLocaleTimeString([], {
                                  hour: "2-digit",
                                  minute: "2-digit",
                                })}
                              </TableCell>
                              <TableCell>{research.results}</TableCell>
                              <TableCell>
                                {research.duration < 60
                                  ? `${research.duration}s`
                                  : `${Math.floor(research.duration / 60)}m ${research.duration % 60}s`}
                              </TableCell>
                              <TableCell className="text-right">
                                <div className="flex justify-end gap-2">
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    className="h-8"
                                    onClick={() => handleViewResults(research.id)}
                                  >
                                    <Eye className="mr-2 h-4 w-4" />
                                    View Results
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
                                        <Download className="mr-2 h-4 w-4" />
                                        <span>Export Results</span>
                                      </DropdownMenuItem>
                                      <DropdownMenuItem>
                                        <Calendar className="mr-2 h-4 w-4" />
                                        <span>View Timeline</span>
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
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="results" className="mt-6">
              {selectedResearch && (
                <>
                  <Card className="mb-6">
                    <CardHeader className="pb-3">
                      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                        <div>
                          <CardTitle>Research Details</CardTitle>
                          <CardDescription>
                            Viewing results for research conducted on{" "}
                            {new Date(
                              researchHistory.find((r) => r.id === selectedResearch)?.timestamp || "",
                            ).toLocaleDateString()}
                          </CardDescription>
                        </div>
                        <Button
                          variant="outline"
                          size="sm"
                          className="w-full sm:w-auto"
                          onClick={() => setActiveTab("list")}
                        >
                          <ChevronDown className="mr-2 h-4 w-4 rotate-90" />
                          Back to Research List
                        </Button>
                      </div>
                    </CardHeader>
                    <CardContent>
                      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                        <div className="space-y-1">
                          <h4 className="text-sm font-medium text-muted-foreground">Character</h4>
                          <div className="flex items-center gap-2">
                            <Avatar className="h-6 w-6">
                              <AvatarImage
                                src={
                                  researchHistory.find((r) => r.id === selectedResearch)?.character.avatar ||
                                  "/placeholder.svg" ||
                                  "/placeholder.svg"
                                }
                                alt={
                                  researchHistory.find((r) => r.id === selectedResearch)?.character.name || "Character"
                                }
                              />
                              <AvatarFallback>
                                {(
                                  researchHistory.find((r) => r.id === selectedResearch)?.character.name || "CH"
                                ).substring(0, 2)}
                              </AvatarFallback>
                            </Avatar>
                            <span className="font-medium">
                              {researchHistory.find((r) => r.id === selectedResearch)?.character.name}
                            </span>
                          </div>
                        </div>
                        <div className="space-y-1">
                          <h4 className="text-sm font-medium text-muted-foreground">Query</h4>
                          <p className="font-medium">{researchHistory.find((r) => r.id === selectedResearch)?.query}</p>
                        </div>
                        <div className="space-y-1">
                          <h4 className="text-sm font-medium text-muted-foreground">Source</h4>
                          <Badge variant="outline">
                            {researchHistory.find((r) => r.id === selectedResearch)?.source}
                          </Badge>
                        </div>
                        <div className="space-y-1">
                          <h4 className="text-sm font-medium text-muted-foreground">Timestamp</h4>
                          <div className="flex items-center gap-1">
                            <Calendar className="h-4 w-4 text-muted-foreground" />
                            <span>
                              {new Date(
                                researchHistory.find((r) => r.id === selectedResearch)?.timestamp || "",
                              ).toLocaleDateString()}
                            </span>
                            <Clock className="ml-2 h-4 w-4 text-muted-foreground" />
                            <span>
                              {new Date(
                                researchHistory.find((r) => r.id === selectedResearch)?.timestamp || "",
                              ).toLocaleTimeString([], {
                                hour: "2-digit",
                                minute: "2-digit",
                              })}
                            </span>
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>

                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-lg font-medium">Research Results</h3>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-muted-foreground">{researchResults.length} results found</span>
                        <Select defaultValue="relevance">
                          <SelectTrigger className="w-[180px]">
                            <SelectValue placeholder="Sort by" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="relevance">Sort by Relevance</SelectItem>
                            <SelectItem value="date-desc">Sort by Date (Newest)</SelectItem>
                            <SelectItem value="date-asc">Sort by Date (Oldest)</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                    </div>

                    {researchResults.map((result) => (
                      <Card key={result.id}>
                        <CardContent className="p-4">
                          <div className="space-y-2">
                            <div className="flex items-start justify-between">
                              <h4 className="font-medium text-primary hover:underline">
                                <a href={result.url} target="_blank" rel="noopener noreferrer">
                                  {result.title}
                                </a>
                              </h4>
                              <Badge variant="outline" className="ml-2">
                                {Math.round(result.relevance * 100)}% Match
                              </Badge>
                            </div>
                            <div className="flex items-center gap-2 text-sm text-muted-foreground">
                              <span>{result.source}</span>
                              <span>•</span>
                              <span>
                                {new Date(result.timestamp).toLocaleDateString()} at{" "}
                                {new Date(result.timestamp).toLocaleTimeString([], {
                                  hour: "2-digit",
                                  minute: "2-digit",
                                })}
                              </span>
                            </div>
                            <p className="text-sm">{result.snippet}</p>
                            <div className="flex items-center gap-2 pt-2">
                              <Button variant="outline" size="sm" className="h-8 gap-1" asChild>
                                <a href={result.url} target="_blank" rel="noopener noreferrer">
                                  <ExternalLink className="h-4 w-4" />
                                  <span>Visit Source</span>
                                </a>
                              </Button>
                              <Button variant="outline" size="sm" className="h-8 gap-1">
                                <Download className="h-4 w-4" />
                                <span>Save to Knowledge Base</span>
                              </Button>
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                </>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}
