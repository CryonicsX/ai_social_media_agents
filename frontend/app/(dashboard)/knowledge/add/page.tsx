"use client"

import { useState, useEffect } from "react"
import { FileText, Globe, Plus, Upload, X, Loader2, Check, AlertCircle, Brain, Zap, Shield, Info } from "lucide-react"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { DashboardHeader } from "@/components/dashboard-header"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "sonner"

interface Character {
  id: string
  name: string
  avatar_url: string | null
}

interface ProcessingResult {
  success: boolean
  memory_id: string
  content: string
  message: string
  error: string | null
}

export default function AddKnowledgePage() {
  const { token } = useAuth()
  const [activeTab, setActiveTab] = useState("text")
  const [characters, setCharacters] = useState<Character[]>([])
  const [selectedCharacters, setSelectedCharacters] = useState<string[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isProcessing, setIsProcessing] = useState(false)

  // File upload state
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([])
  const [processingType, setProcessingType] = useState("extract_key_information")
  const [category, setCategory] = useState("Documentation")
  const [priority, setPriority] = useState("Medium")
  const [autoUpdate, setAutoUpdate] = useState(false)
  const [privateKnowledge, setPrivateKnowledge] = useState(true)
  const [notifications, setNotifications] = useState(true)

  // URL state
  const [urlInput, setUrlInput] = useState("")
  const [urls, setUrls] = useState<string[]>([])

  // Text state
  const [textContent, setTextContent] = useState("")
  const [textSource, setTextSource] = useState("manual_entry")
  const [textImportance, setTextImportance] = useState(5)
  const [textTags, setTextTags] = useState("")

  // Processing results
  const [results, setResults] = useState<ProcessingResult[]>([])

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
      } finally {
        setIsLoading(false)
      }
    }

    if (token) {
      fetchCharacters()
    }
  }, [token])

  const toggleCharacterSelection = (characterId: string) => {
    setSelectedCharacters((prev) =>
      prev.includes(characterId) ? prev.filter((id) => id !== characterId) : [...prev, characterId],
    )
  }

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files)
      setUploadedFiles((prev) => [...prev, ...newFiles])
    }
  }

  const removeFile = (index: number) => {
    setUploadedFiles((prev) => prev.filter((_, i) => i !== index))
  }

  const addUrl = () => {
    if (urlInput.trim() && !urls.includes(urlInput.trim())) {
      setUrls((prev) => [...prev, urlInput.trim()])
      setUrlInput("")
    }
  }

  const removeUrl = (index: number) => {
    setUrls((prev) => prev.filter((_, i) => i !== index))
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && urlInput.trim()) {
      addUrl()
    }
  }

  const processFiles = async (characterId: string) => {
    if (uploadedFiles.length === 0) return null

    const formData = new FormData()
    
    uploadedFiles.forEach(file => {
      formData.append('files', file)
    })
    
    formData.append('processing_type', processingType)
    formData.append('category', category)
    formData.append('priority', priority)
    formData.append('auto_update', autoUpdate.toString())
    formData.append('private_knowledge', privateKnowledge.toString())
    formData.append('notifications', notifications.toString())

    try {
      const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${characterId}/files`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        },
        body: formData
      })

      const data = await response.json()
      return data
    } catch (error) {
      console.error('File upload error:', error)
      throw error
    }
  }

  const processUrls = async (characterId: string) => {
    if (urls.length === 0) return null

    try {
      const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${characterId}/urls`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ urls })
      })

      const data = await response.json()
      return data
    } catch (error) {
      console.error('URL processing error:', error)
      throw error
    }
  }

  const processText = async (characterId: string) => {
    if (!textContent.trim()) return null

    const tags = textTags.split(',').map(tag => tag.trim()).filter(tag => tag.length > 0)

    try {
      const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${characterId}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          content: textContent,
          source: textSource,
          importance: textImportance,
          tags: tags
        })
      })

      const data = await response.json()
      return data
    } catch (error) {
      console.error('Text processing error:', error)
      throw error
    }
  }

  const handleProcess = async () => {
    if (selectedCharacters.length === 0) {
      toast.error("Please select at least one character")
      return
    }

    setIsProcessing(true)
    setResults([])

    try {
      const processingResults: ProcessingResult[] = []

      for (const characterId of selectedCharacters) {
        const character = characters.find(c => c.id === characterId)
        if (!character) continue

        try {
          let result = null

          if (activeTab === "upload" && uploadedFiles.length > 0) {
            result = await processFiles(characterId)
          } else if (activeTab === "url" && urls.length > 0) {
            result = await processUrls(characterId)
          } else if (activeTab === "text" && textContent.trim()) {
            result = await processText(characterId)
          }

          if (result) {
            processingResults.push({
              success: result.success,
              memory_id: result.memory_id || 'N/A',
              content: `${character.name}: ${result.message || result.content}`,
              message: result.message || 'Processing completed',
              error: result.error
            })
          }
        } catch (error) {
          processingResults.push({
            success: false,
            memory_id: 'N/A',
            content: `${character.name}: Processing failed`,
            message: 'Processing failed',
            error: error instanceof Error ? error.message : 'Unknown error'
          })
        }
      }

      setResults(processingResults)

      const successCount = processingResults.filter(r => r.success).length
      const failureCount = processingResults.filter(r => !r.success).length

      if (successCount > 0) {
        toast.success(`Successfully processed knowledge for ${successCount} character(s)`)
        
        // Reset form
        if (activeTab === "upload") {
          setUploadedFiles([])
        } else if (activeTab === "url") {
          setUrls([])
        } else if (activeTab === "text") {
          setTextContent("")
          setTextTags("")
        }
      }

      if (failureCount > 0) {
        toast.error(`Failed to process knowledge for ${failureCount} character(s)`)
      }

    } catch (error) {
      console.error("Processing error:", error)
      toast.error("Failed to process knowledge")
    } finally {
      setIsProcessing(false)
    }
  }

  const canProcess = () => {
    if (selectedCharacters.length === 0) return false
    
    if (activeTab === "upload") return uploadedFiles.length > 0
    if (activeTab === "url") return urls.length > 0
    if (activeTab === "text") return textContent.trim().length > 0
    
    return false
  }

  if (isLoading) {
    return (
      <div className="flex flex-col w-full">
        <DashboardHeader 
          breadcrumbs={[
            { title: "Knowledge", href: "/knowledge" },
            { title: "Add Knowledge" }
          ]}
        />
        <div className="flex-1 p-4 md:p-6">
          <div className="mx-auto max-w-6xl">
            <div className="flex items-center justify-center h-64">
              <Loader2 className="h-8 w-8 animate-spin" />
            </div>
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
          { title: "Add Knowledge" }
        ]}
      >
        <Button
          onClick={handleProcess}
          disabled={isProcessing || !canProcess()}
          className="h-8"
        >
          {isProcessing ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Processing...
            </>
          ) : (
            "Add Knowledge"
          )}
        </Button>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">

          {/* Info Section */}
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Smart Processing</CardTitle>
                <Brain className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">
                  AI automatically extracts key information and creates structured memories for your characters
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Instant Learning</CardTitle>
                <Zap className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">
                  Characters immediately gain access to new knowledge and can use it in conversations
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Secure Storage</CardTitle>
                <Shield className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">
                  All knowledge is securely stored and tagged for easy retrieval and management
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Results */}
          {results.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Processing Results</CardTitle>
                <CardDescription>Knowledge processing completed</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {results.map((result, index) => (
                    <div key={index} className={`flex items-start gap-3 p-4 rounded-lg border ${
                      result.success 
                        ? 'border-green-200 bg-green-50 dark:border-green-800 dark:bg-green-950' 
                        : 'border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-950'
                    }`}>
                      {result.success ? (
                        <Check className="h-5 w-5 text-green-600 dark:text-green-400 mt-0.5 flex-shrink-0" />
                      ) : (
                        <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400 mt-0.5 flex-shrink-0" />
                      )}
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-green-800 dark:text-green-200">{result.content}</p>
                        {result.error && (
                          <p className="text-xs text-red-700 dark:text-red-300 mt-1">{result.error}</p>
                        )}
                        {result.memory_id !== 'N/A' && (
                          <div className="mt-2 p-2 bg-background/50 rounded border">
                            <p className="text-xs font-mono text-muted-foreground">Memory ID: {result.memory_id}</p>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2 space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Knowledge Source</CardTitle>
                  <CardDescription>Choose how to add knowledge</CardDescription>
                </CardHeader>
                <CardContent>
                  <Tabs value={activeTab} onValueChange={setActiveTab}>
                    <TabsList className="grid w-full grid-cols-3">
                      <TabsTrigger value="text">Enter Text</TabsTrigger>
                      <TabsTrigger value="url">Add URLs</TabsTrigger>
                      <TabsTrigger value="upload">Upload Files</TabsTrigger>
                    </TabsList>

                    {/* Text Tab */}
                    <TabsContent value="text" className="space-y-4 pt-4">
                      <div className="space-y-4">
                        <div className="space-y-2">
                          <Label htmlFor="text-content">Content *</Label>
                          <Textarea
                            id="text-content"
                            placeholder="Enter the knowledge content..."
                            rows={8}
                            value={textContent}
                            onChange={(e) => setTextContent(e.target.value)}
                          />
                        </div>
                        
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                          <div className="space-y-2">
                            <Label htmlFor="text-source">Source</Label>
                            <Input
                              id="text-source"
                              placeholder="e.g., manual_entry, documentation"
                              value={textSource}
                              onChange={(e) => setTextSource(e.target.value)}
                            />
                          </div>
                          
                          <div className="space-y-2">
                            <Label htmlFor="text-importance">Importance (1-10)</Label>
                            <Select value={textImportance.toString()} onValueChange={(value) => setTextImportance(parseInt(value))}>
                              <SelectTrigger>
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((value) => (
                                  <SelectItem key={value} value={value.toString()}>
                                    {value}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                        </div>
                        
                        <div className="space-y-2">
                          <Label htmlFor="text-tags">Tags (comma separated)</Label>
                          <Input
                            id="text-tags"
                            placeholder="e.g., documentation, api, tutorial"
                            value={textTags}
                            onChange={(e) => setTextTags(e.target.value)}
                          />
                        </div>
                      </div>
                    </TabsContent>

                    {/* URL Tab */}
                    <TabsContent value="url" className="space-y-4 pt-4">
                      <div className="space-y-2">
                        <Label htmlFor="url-input">Add URLs</Label>
                        <div className="flex gap-2">
                          <Input
                            id="url-input"
                            placeholder="https://example.com/article"
                            value={urlInput}
                            onChange={(e) => setUrlInput(e.target.value)}
                            onKeyPress={handleKeyPress}
                          />
                          <Button onClick={addUrl} disabled={!urlInput.trim()}>
                            <Plus className="h-4 w-4" />
                          </Button>
                        </div>
                        <p className="text-xs text-muted-foreground">
                          Add URLs to web pages, articles, or documents
                        </p>
                      </div>

                      {urls.length > 0 && (
                        <div className="space-y-2">
                          <Label>Added URLs ({urls.length})</Label>
                          <div className="rounded-lg border">
                            {urls.map((url, index) => (
                              <div key={index} className="flex items-center justify-between border-b p-3 last:border-0">
                                <div className="flex items-center gap-2 flex-1">
                                  <Globe className="h-4 w-4 text-muted-foreground" />
                                  <span className="text-sm truncate">{url}</span>
                                </div>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-8 w-8"
                                  onClick={() => removeUrl(index)}
                                >
                                  <X className="h-4 w-4" />
                                </Button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </TabsContent>

                    {/* Upload Tab */}
                    <TabsContent value="upload" className="space-y-4 pt-4">
                      <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
                        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                          <Upload className="h-6 w-6 text-primary" />
                        </div>
                        <h3 className="mt-4 text-lg font-medium">Upload Files</h3>
                        <p className="mt-2 text-sm text-muted-foreground">
                          Select documents to add to knowledge base
                        </p>
                        <div className="mt-4">
                          <Input 
                            type="file" 
                            className="hidden" 
                            id="file-upload" 
                            multiple 
                            onChange={handleFileUpload}
                            accept=".pdf,.doc,.docx,.txt,.csv,.xlsx,.xls"
                          />
                          <Button asChild variant="outline">
                            <label htmlFor="file-upload">Select Files</label>
                          </Button>
                        </div>
                        <p className="mt-2 text-xs text-muted-foreground">
                          Supported: PDF, DOC, DOCX, TXT, CSV, XLSX (Max 10MB per file)
                        </p>
                      </div>

                      {uploadedFiles.length > 0 && (
                        <div className="space-y-2">
                          <Label>Uploaded Files ({uploadedFiles.length})</Label>
                          <div className="rounded-lg border">
                            {uploadedFiles.map((file, index) => (
                              <div key={index} className="flex items-center justify-between border-b p-3 last:border-0">
                                <div className="flex items-center gap-2">
                                  <FileText className="h-4 w-4 text-muted-foreground" />
                                  <div>
                                    <p className="text-sm font-medium">{file.name}</p>
                                    <p className="text-xs text-muted-foreground">
                                      {(file.size / 1024 / 1024).toFixed(2)} MB
                                    </p>
                                  </div>
                                </div>
                                <Button
                                  variant="ghost"
                                  size="icon"
                                  className="h-8 w-8"
                                  onClick={() => removeFile(index)}
                                >
                                  <X className="h-4 w-4" />
                                </Button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* File Processing Options */}
                      {uploadedFiles.length > 0 && (
                        <div className="space-y-4">
                          <Separator />
                          <div className="space-y-4">
                            <div className="space-y-2">
                              <Label>Processing Type</Label>
                              <Select value={processingType} onValueChange={setProcessingType}>
                                <SelectTrigger>
                                  <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                  <SelectItem value="extract_key_information">Extract Key Information</SelectItem>
                                  <SelectItem value="summarize">Summarize Content</SelectItem>
                                  <SelectItem value="full_content">Process Full Content</SelectItem>
                                </SelectContent>
                              </Select>
                            </div>
                            
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                              <div className="space-y-2">
                                <Label>Category</Label>
                                <Select value={category} onValueChange={setCategory}>
                                  <SelectTrigger>
                                    <SelectValue />
                                  </SelectTrigger>
                                  <SelectContent>
                                    <SelectItem value="Documentation">Documentation</SelectItem>
                                    <SelectItem value="Project Documents">Project Documents</SelectItem>
                                    <SelectItem value="Technical">Technical</SelectItem>
                                    <SelectItem value="Business">Business</SelectItem>
                                    <SelectItem value="Reference">Reference</SelectItem>
                                  </SelectContent>
                                </Select>
                              </div>
                              
                              <div className="space-y-2">
                                <Label>Priority</Label>
                                <Select value={priority} onValueChange={setPriority}>
                                  <SelectTrigger>
                                    <SelectValue />
                                  </SelectTrigger>
                                  <SelectContent>
                                    <SelectItem value="High">High</SelectItem>
                                    <SelectItem value="Medium">Medium</SelectItem>
                                    <SelectItem value="Low">Low</SelectItem>
                                  </SelectContent>
                                </Select>
                              </div>
                            </div>
                            
                            <div className="flex flex-wrap gap-4">
                              <div className="flex items-center space-x-2">
                                <Checkbox 
                                  id="auto-update" 
                                  checked={autoUpdate}
                                  onCheckedChange={(checked) => setAutoUpdate(checked as boolean)}
                                />
                                <Label htmlFor="auto-update" className="text-sm">Auto-update</Label>
                              </div>
                              
                              <div className="flex items-center space-x-2">
                                <Checkbox 
                                  id="private-knowledge" 
                                  checked={privateKnowledge}
                                  onCheckedChange={(checked) => setPrivateKnowledge(checked as boolean)}
                                />
                                <Label htmlFor="private-knowledge" className="text-sm">Private knowledge</Label>
                              </div>
                              
                              <div className="flex items-center space-x-2">
                                <Checkbox 
                                  id="notifications" 
                                  checked={notifications}
                                  onCheckedChange={(checked) => setNotifications(checked as boolean)}
                                />
                                <Label htmlFor="notifications" className="text-sm">Notifications</Label>
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            </div>

            {/* Character Selection */}
            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Select Characters</CardTitle>
                  <CardDescription>Choose which characters will learn this knowledge</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {characters.map((character) => (
                      <div
                        key={character.id}
                        className={`flex items-center justify-between rounded-lg border p-3 cursor-pointer transition-colors ${
                          selectedCharacters.includes(character.id)
                            ? "border-primary bg-primary/5"
                            : "hover:bg-muted"
                        }`}
                        onClick={() => toggleCharacterSelection(character.id)}
                      >
                        <div className="flex items-center gap-3">
                          <Avatar className="h-8 w-8">
                            <AvatarImage 
                              src={character.avatar_url || `https://api.dicebear.com/7.x/personas/svg?seed=${character.name}`} 
                              alt={character.name} 
                            />
                            <AvatarFallback>{character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                          </Avatar>
                          <span className="text-sm font-medium">{character.name}</span>
                        </div>
                        <Checkbox 
                          checked={selectedCharacters.includes(character.id)}
                          onChange={() => toggleCharacterSelection(character.id)}
                        />
                      </div>
                    ))}
                  </div>
                  
                  {selectedCharacters.length > 0 && (
                    <div className="mt-4 pt-4 border-t">
                      <div className="flex flex-wrap gap-2">
                        {selectedCharacters.map((characterId) => {
                          const character = characters.find(c => c.id === characterId)
                          return character ? (
                            <Badge key={characterId} variant="secondary" className="flex items-center gap-1">
                              {character.name}
                              <Button
                                variant="ghost"
                                size="icon"
                                className="h-4 w-4 p-0"
                                onClick={(e) => {
                                  e.stopPropagation()
                                  toggleCharacterSelection(characterId)
                                }}
                              >
                                <X className="h-3 w-3" />
                              </Button>
                            </Badge>
                          ) : null
                        })}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>

          {/* How it Works Section */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Info className="h-5 w-5" />
                How Knowledge Processing Works
              </CardTitle>
              <CardDescription>
                Understanding the knowledge processing pipeline
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-6 md:grid-cols-3">
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-medium">
                      1
                    </div>
                    <h3 className="font-medium">Content Analysis</h3>
                  </div>
                  <p className="text-sm text-muted-foreground pl-10">
                    AI analyzes your content to identify key concepts, entities, and relationships. For URLs, we extract and process the web content. For files, we parse and understand the document structure.
                  </p>
                </div>
                
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-medium">
                      2
                    </div>
                    <h3 className="font-medium">Memory Creation</h3>
                  </div>
                  <p className="text-sm text-muted-foreground pl-10">
                    The processed information is converted into structured memory entries with importance scores, tags, and source attribution. Each memory gets a unique ID for tracking.
                  </p>
                </div>
                
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-medium">
                      3
                    </div>
                    <h3 className="font-medium">Character Integration</h3>
                  </div>
                  <p className="text-sm text-muted-foreground pl-10">
                    Selected characters immediately gain access to the new knowledge and can reference it in conversations, making responses more accurate and informed.
                  </p>
                </div>
              </div>

              <div className="mt-6 p-4 rounded-lg bg-muted">
                <h4 className="font-medium mb-2">💡 Tips for Better Results</h4>
                <ul className="text-sm text-muted-foreground space-y-1">
                  <li>• Use descriptive tags to make knowledge easily searchable</li>
                  <li>• Set appropriate importance levels (1-10) to prioritize critical information</li>
                  <li>• Include source information for better context and credibility</li>
                  <li>• For URLs, ensure they contain substantial text content (not just images)</li>
                  <li>• For files, use common formats (PDF, DOC, TXT) for best processing results</li>
                </ul>
              </div>

              <div className="mt-4 p-4 rounded-lg border border-blue-200 bg-blue-50 dark:border-blue-800 dark:bg-blue-950">
                <h4 className="font-medium mb-2 text-blue-800 dark:text-blue-200">🔍 What Happens After Processing</h4>
                <p className="text-sm text-blue-700 dark:text-blue-300">
                  Once knowledge is processed, it becomes part of your character's memory system. Characters can:
                </p>
                <ul className="text-sm text-blue-700 dark:text-blue-300 mt-2 space-y-1">
                  <li>• Answer questions based on the new knowledge</li>
                  <li>• Reference specific facts and details in conversations</li>
                  <li>• Make connections between different pieces of information</li>
                  <li>• Provide more accurate and contextual responses</li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}