"use client"

import { useState, useEffect } from "react"
import { ArrowLeft, Check, ChevronRight, FileText, Globe, Brain, Zap, Plus, X, Loader2, AlertCircle } from "lucide-react"
import Link from "next/link"
import { useRouter } from "next/navigation"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Slider } from "@/components/ui/slider"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Checkbox } from "@/components/ui/checkbox"
import { DashboardHeader } from "@/components/dashboard-header"
import { Stepper, StepContainer, StepNavigation } from "@/components/ui/stepper"
import { api } from "@/lib/api"
import { useAuth } from "@/contexts/auth-context"
import { toast } from "sonner"

interface ProcessingResult {
  success: boolean
  memory_id: string
  content: string
  message: string
  error: string | null
}

const STEPS = [
  { id: "character", title: "Character Info", description: "Basic character details" },
  { id: "platform", title: "Platform Setup", description: "Connect to social platforms" },
  { id: "knowledge", title: "Add Knowledge", description: "Provide character knowledge" },
  { id: "behavior", title: "Create Behavior", description: "Define character behavior" },
  { id: "review", title: "Review", description: "Review and complete setup" }
]

export default function CreateCharacterPage() {
  const router = useRouter()
  const { isAuthenticated } = useAuth()
  const [currentStep, setCurrentStep] = useState(0)
  const [isLoading, setIsLoading] = useState(false)
  
  // Form data states
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    is_public: false
  })
  
  const [createdCharacter, setCreatedCharacter] = useState<any>(null)
  const [platforms, setPlatforms] = useState<any[]>([])
  const [selectedPlatform, setSelectedPlatform] = useState<any>(null)
  const [showPlatformModal, setShowPlatformModal] = useState(false)
  const [platformCredentials, setPlatformCredentials] = useState({
    cookies: "",
    language: "en",
    proxy: "",
    captcha_solver: ""
  })
  
  // Knowledge step states
  const [activeKnowledgeTab, setActiveKnowledgeTab] = useState("text")
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([])
  const [processingType, setProcessingType] = useState("extract_key_information")
  const [category, setCategory] = useState("Documentation")
  const [priority, setPriority] = useState("Medium")
  const [autoUpdate, setAutoUpdate] = useState(false)
  const [privateKnowledge, setPrivateKnowledge] = useState(true)
  const [notifications, setNotifications] = useState(true)
  const [urlInput, setUrlInput] = useState("")
  const [urls, setUrls] = useState<string[]>([])
  const [textContent, setTextContent] = useState("")
  const [textSource, setTextSource] = useState("manual_entry")
  const [textImportance, setTextImportance] = useState(5)
  const [textTags, setTextTags] = useState("")
  const [knowledgeResults, setKnowledgeResults] = useState<ProcessingResult[]>([])
  
  // Behavior step states
  const [behaviorPrompt, setBehaviorPrompt] = useState("")
  const [behaviorResults, setBehaviorResults] = useState<any>(null)
  
  // Platform connection states
  const [connectedPlatforms, setConnectedPlatforms] = useState<any[]>([])

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }))
  }
  
  const handleNext = () => {
    if (currentStep < STEPS.length - 1) {
      setCurrentStep(prev => prev + 1)
    }
  }
  
  const handlePrevious = () => {
    if (currentStep > 0) {
      setCurrentStep(prev => prev - 1)
    }
  }
  
  const handleSkip = () => {
    handleNext()
  }
  
  const canProceedToNextStep = () => {
    switch (currentStep) {
      case 0: // Character step
        return formData.name.trim() && formData.description.trim() && createdCharacter
      case 1: // Platform step
        return true // Platform connection is optional
      case 2: // Knowledge step
        return true // Knowledge addition is optional
      case 3: // Behavior step
        return true // Behavior creation is optional
      case 4: // Review step
        return true // This is the final step
      default:
        return false
    }
  }

  const handleCreateCharacter = async () => {
    if (!isAuthenticated) {
      toast.error("You must be logged in to create a character")
      return
    }

    if (!formData.name.trim() || !formData.description.trim()) {
      toast.error("Please fill in all required fields")
      return
    }

    setIsLoading(true)
    try {
      const characterData = {
        name: formData.name,
        description: formData.description,
        is_public: formData.is_public
      }

      const response = await api.createCharacter(characterData)
      
      if (response.success) {
        setCreatedCharacter(response.data)
        toast.success("Character created successfully!")
        await fetchPlatforms()
        handleNext() // Move to next step
      } else {
        toast.error(response.error || "Failed to create character")
      }
    } catch (error) {
      console.error('Error creating character:', error)
      toast.error("An unexpected error occurred")
    } finally {
      setIsLoading(false)
    }
  }

  const fetchPlatforms = async () => {
    try {
      const response = await api.getPlatforms()
      if (response.success) {
        setPlatforms(response.data?.filter((p: any) => p.status === 'active') || [])
      }
    } catch (error) {
      console.error('Error fetching platforms:', error)
    }
  }
  
  // Fetch platforms when character is created
  useEffect(() => {
    if (createdCharacter && currentStep === 1) {
      fetchPlatforms()
    }
  }, [createdCharacter, currentStep])

  const handlePlatformConnect = async () => {
    if (!createdCharacter || !selectedPlatform) return

    // Validate required fields
    if (!platformCredentials.cookies.trim()) {
      toast.error("Cookies are required")
      return
    }

    setIsLoading(true)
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
        setIsLoading(false)
        return
      }

      const credentials = {
        cookies: cookiesArray,
        language: platformCredentials.language || "en",
        ...(platformCredentials.proxy && { proxy: platformCredentials.proxy }),
        ...(platformCredentials.captcha_solver && { captcha_solver: platformCredentials.captcha_solver })
      }

      const response = await api.connectCharacterToPlatform(
        createdCharacter.id,
        selectedPlatform.name,
        credentials
      )
      
      if (response.success) {
        toast.success(`Successfully connected to ${selectedPlatform.display_name}!`)
        // Add the connected platform to the list
        setConnectedPlatforms(prev => [...prev, {
          platform: selectedPlatform,
          accountInfo: response.data?.account_info || {
            username: "Connected Account",
            profile_image: null,
            follower_count: null
          }
        }])
        setShowPlatformModal(false)
        setPlatformCredentials({
          cookies: "",
          language: "en",
          proxy: "",
          captcha_solver: ""
        })
      } else {
        toast.error(response.error || "Failed to connect to platform")
      }
    } catch (error) {
      console.error('Error connecting to platform:', error)
      toast.error("An unexpected error occurred")
    } finally {
      setIsLoading(false)
    }
  }

  const openPlatformModal = (platform: any) => {
    setSelectedPlatform(platform)
    setShowPlatformModal(true)
  }
  
  // Knowledge step functions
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

  const handleAddKnowledge = async () => {
    if (!createdCharacter) {
      toast.error("Character must be created first")
      return
    }

    setIsLoading(true)
    try {
      let results: ProcessingResult[] = []

      if (activeKnowledgeTab === "text" && textContent.trim()) {
        const token = localStorage.getItem('access_token')
        const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${createdCharacter.id}`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            content: textContent,
            source: textSource,
            importance: textImportance,
            tags: textTags.split(",").map(tag => tag.trim()).filter(Boolean),
            category,
            priority,
            auto_update: autoUpdate,
            is_private: privateKnowledge
          })
        })
        const responseData = await response.json()
        
        if (response.ok) {
          results.push({
            success: true,
            memory_id: responseData.memory_id || 'unknown',
            content: textContent.substring(0, 100) + "...",
            message: "Text knowledge added successfully",
            error: null
          })
        } else {
          results.push({
            success: false,
            memory_id: "",
            content: textContent.substring(0, 100) + "...",
            message: "Failed to add text knowledge",
            error: responseData.detail || "Unknown error"
          })
        }
      }

      if (activeKnowledgeTab === "urls" && urls.length > 0) {
        for (const url of urls) {
          try {
            const token = localStorage.getItem('access_token')
            const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${createdCharacter.id}/urls`, {
              method: 'POST',
              headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
              },
              body: JSON.stringify({
                urls: [url],
                processing_type: processingType,
                category,
                priority,
                auto_update: autoUpdate,
                private_knowledge: privateKnowledge,
                notifications
              })
            })
            const responseData = await response.json()
            
            if (response.ok) {
              results.push({
                success: true,
                memory_id: responseData.memory_id || 'unknown',
                content: url,
                message: "URL knowledge added successfully",
                error: null
              })
            } else {
              results.push({
                success: false,
                memory_id: "",
                content: url,
                message: "Failed to add URL knowledge",
                error: responseData.detail || "Unknown error"
              })
            }
          } catch (error) {
            results.push({
              success: false,
              memory_id: "",
              content: url,
              message: "Failed to add URL knowledge",
              error: error instanceof Error ? error.message : "Unknown error"
            })
          }
        }
      }

      if (activeKnowledgeTab === "files" && uploadedFiles.length > 0) {
        for (const file of uploadedFiles) {
          try {
            const token = localStorage.getItem('access_token')
            const formData = new FormData()
            formData.append('file', file)
            formData.append('processing_type', processingType)
            formData.append('category', category)
            formData.append('priority', priority)
            formData.append('auto_update', autoUpdate.toString())
            formData.append('private_knowledge', privateKnowledge.toString())
            formData.append('notifications', notifications.toString())
            
            const response = await fetch(`http://localhost:8000/api/v1/knowledge/characters/${createdCharacter.id}/files`, {
              method: 'POST',
              headers: {
                'Authorization': `Bearer ${token}`
              },
              body: formData
            })
            const responseData = await response.json()
            
            if (response.ok) {
              results.push({
                success: true,
                memory_id: responseData.memory_id || 'unknown',
                content: file.name,
                message: "File knowledge added successfully",
                error: null
              })
            } else {
              results.push({
                success: false,
                memory_id: "",
                content: file.name,
                message: "Failed to add file knowledge",
                error: responseData.detail || "Unknown error"
              })
            }
          } catch (error) {
            results.push({
              success: false,
              memory_id: "",
              content: file.name,
              message: "Failed to add file knowledge",
              error: error instanceof Error ? error.message : "Unknown error"
            })
          }
        }
      }

      setKnowledgeResults(results)
      if (results.some(r => r.success)) {
        toast.success(`Successfully added ${results.filter(r => r.success).length} knowledge items`)
      }
      
    } catch (error) {
      console.error('Error adding knowledge:', error)
      toast.error("Failed to add knowledge")
    } finally {
      setIsLoading(false)
    }
  }
  
  const handleCreateBehavior = async () => {
    if (!createdCharacter || !behaviorPrompt.trim()) {
      toast.error("Please enter a behavior description")
      return
    }

    setIsLoading(true)
    try {
      const response = await api.createBehavior(createdCharacter.id, {
        platform: "twitter",
        behavior_prompt: behaviorPrompt
      })
      
      if (response.success) {
        setBehaviorResults(response.data)
        toast.success("Behavior plan created successfully!")
      } else {
        toast.error(response.error || "Failed to create behavior plan")
      }
    } catch (error) {
      console.error('Error creating behavior:', error)
      toast.error("Failed to create behavior plan")
    } finally {
      setIsLoading(false)
    }
  }
  
  const handleComplete = () => {
    toast.success("Character creation completed successfully!")
    router.push('/characters')
  }
  
  const handleStartBehavior = async (behaviorId: string) => {
    if (!createdCharacter) return
    
    setIsLoading(true)
    try {
      const response = await api.startBehavior(createdCharacter.id, behaviorId)
      if (response.success) {
        toast.success("Behavior started successfully!")
        setBehaviorResults(prev => prev ? { ...prev, status: 'running' } : null)
      } else {
        toast.error(response.error || "Failed to start behavior")
      }
    } catch (error) {
      console.error('Error starting behavior:', error)
      toast.error("Failed to start behavior")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Characters", href: "/characters" },
          { title: "Create Character" }
        ]}
      >
        {currentStep === STEPS.length - 1 && (
          <Button size="sm" className="h-8 gap-1" onClick={handleComplete}>
            Complete Setup
          </Button>
        )}
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-2xl space-y-6">
          
          {/* Step Content */}
          {currentStep === 0 && (
            <div className="space-y-6">
              {/* Progress Bar */}
              <div className="flex items-center justify-center mb-8">
                <Stepper steps={STEPS} currentStep={currentStep} className="max-w-md" />
              </div>
              
              <StepContainer 
                title="Create Your Character" 
                description="Enter basic details to create your AI character."
              >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Brain className="h-5 w-5 text-primary" />
                    Character Information
                  </CardTitle>
                  <CardDescription>
                    Enter the basic details for your AI character. The description will be used to generate personality traits and characteristics.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="space-y-2">
                    <Label htmlFor="name">Character Name *</Label>
                    <Input
                      id="name"
                      placeholder="Enter character name (e.g., bitfoot_kol_operator)"
                      value={formData.name}
                      onChange={(e) => handleInputChange('name', e.target.value)}
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="description">Character Description/Prompt *</Label>
                    <Textarea 
                      id="description" 
                      placeholder="Describe your character in detail. What's their personality, background, expertise, and communication style? The more detailed you are, the better your character will perform." 
                      rows={6}
                      value={formData.description}
                      onChange={(e) => handleInputChange('description', e.target.value)}
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="visibility">Character Visibility</Label>
                      <span className="text-sm text-muted-foreground">
                        {formData.is_public ? "Public" : "Private"}
                      </span>
                    </div>
                    <RadioGroup
                      id="visibility"
                      value={formData.is_public ? "public" : "private"}
                      onValueChange={(value) => handleInputChange('is_public', value === "public")}
                      className="flex flex-col space-y-1"
                    >
                      <div className="flex items-center space-x-2">
                        <RadioGroupItem value="private" id="private" />
                        <Label htmlFor="private" className="font-normal">
                          Private (Only you can access)
                        </Label>
                      </div>
                      <div className="flex items-center space-x-2">
                        <RadioGroupItem value="public" id="public" />
                        <Label htmlFor="public" className="font-normal">
                          Public (Anyone can access)
                        </Label>
                      </div>
                    </RadioGroup>
                  </div>
                  
                  {!createdCharacter && (
                    <div className="pt-4">
                      <Button onClick={handleCreateCharacter} disabled={isLoading || !formData.name.trim() || !formData.description.trim()}>
                        {isLoading ? "Creating Character..." : "Create Character"}
                        <ChevronRight className="h-4 w-4 ml-2" />
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
              
              {createdCharacter && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Check className="h-5 w-5 text-green-500" />
                      Character Created Successfully!
                    </CardTitle>
                    <CardDescription>Your character has been created with the following details</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    <div className="flex items-center gap-4">
                      <Avatar className="h-20 w-20">
                        <AvatarImage
                          src={`https://api.dicebear.com/7.x/personas/svg?seed=${createdCharacter.name}`}
                          alt={createdCharacter.name}
                        />
                        <AvatarFallback>
                          {createdCharacter.name.substring(0, 2).toUpperCase()}
                        </AvatarFallback>
                      </Avatar>
                      <div>
                        <h2 className="text-xl font-bold">{createdCharacter.name}</h2>
                        <p className="text-sm text-muted-foreground">
                          {createdCharacter.bio?.occupation} • {createdCharacter.bio?.location}
                        </p>
                        <div className="mt-2 flex gap-2">
                          <Badge variant={createdCharacter.is_public ? "default" : "outline"}>
                            {createdCharacter.is_public ? "Public" : "Private"}
                          </Badge>
                          <Badge variant={createdCharacter.is_active ? "default" : "outline"}>
                            {createdCharacter.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
              
              <StepNavigation
                currentStep={currentStep}
                totalSteps={STEPS.length}
                onNext={canProceedToNextStep() ? handleNext : undefined}
                onPrevious={currentStep > 0 ? handlePrevious : undefined}
                isNextDisabled={!canProceedToNextStep()}
                nextLabel="Continue to Platform Setup"
              />
            </StepContainer>
            </div>
          )}

          {/* Platform Setup Step */}
          {currentStep === 1 && (
            <div className="space-y-6">
              {/* Progress Bar */}
              <div className="flex items-center justify-center mb-8">
                <Stepper steps={STEPS} currentStep={currentStep} className="max-w-md" />
              </div>
              
              <StepContainer 
                title="Connect to Social Platforms" 
                description="Choose platforms for your character to interact on."
              >
              {platforms.length > 0 ? (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Globe className="h-5 w-5 text-primary" />
                      Available Platforms
                    </CardTitle>
                    <CardDescription>
                      Choose which social media platforms to connect your character to. Each platform requires specific credentials for authentication.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {platforms.map((platform) => (
                      <div key={platform.name} className="border rounded-lg p-4">
                        <div className="flex items-center justify-between mb-4">
                          <div className="flex items-center gap-3">
                            <div className="flex items-center gap-2">
                              <h3 className="font-medium">{platform.display_name}</h3>
                              <Badge variant="outline">{platform.status}</Badge>
                            </div>
                          </div>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => openPlatformModal(platform)}
                            disabled={isLoading}
                          >
                            Connect
                          </Button>
                        </div>
                        <p className="text-sm text-muted-foreground mb-3">
                          {platform.description}
                        </p>
                        <div className="space-y-2">
                          <div className="text-xs text-muted-foreground">
                            <strong>Supported Actions:</strong> {platform.supported_actions.join(', ')}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            <strong>Required:</strong> {platform.required_credentials.filter((c: any) => c.required).map((c: any) => c.name).join(', ')}
                          </div>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              ) : (
                <Card>
                  <CardContent className="flex flex-col items-center justify-center py-12">
                    <Globe className="h-12 w-12 text-muted-foreground mb-4" />
                    <h3 className="text-lg font-medium mb-2">No Platforms Available</h3>
                    <p className="text-sm text-muted-foreground text-center">
                      There are no active platforms available for connection at the moment.
                      You can proceed to the next step and set up platforms later.
                    </p>
                  </CardContent>
                </Card>
              )}
              
              {/* Connected Platforms */}
              {connectedPlatforms.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Check className="h-5 w-5 text-green-500" />
                      Connected Platforms
                    </CardTitle>
                    <CardDescription>
                      Successfully connected platforms for your character
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {connectedPlatforms.map((connection, index) => (
                        <div key={index} className="flex items-center gap-4 p-4 border rounded-lg">
                          <div className="flex items-center gap-3">
                            <Avatar className="h-10 w-10">
                              <AvatarImage
                                src={connection.accountInfo.profile_image || `https://api.dicebear.com/7.x/personas/svg?seed=${connection.accountInfo.username}`}
                                alt={connection.accountInfo.username}
                              />
                              <AvatarFallback>
                                {connection.platform.display_name.substring(0, 2).toUpperCase()}
                              </AvatarFallback>
                            </Avatar>
                            <div>
                              <div className="font-medium">@{connection.accountInfo.username}</div>
                              <div className="text-sm text-muted-foreground">
                                {connection.platform.display_name}
                                {connection.accountInfo.follower_count && (
                                  <span> • {connection.accountInfo.follower_count} followers</span>
                                )}
                              </div>
                            </div>
                          </div>
                          <Badge variant="secondary" className="ml-auto">
                            Connected
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}
              
              <div className="text-center text-sm text-muted-foreground mb-4">
                💡 You can skip this step and connect platforms later
              </div>
              
              <StepNavigation
                currentStep={currentStep}
                totalSteps={STEPS.length}
                onNext={handleNext}
                onPrevious={handlePrevious}
                onSkip={handleSkip}
                showSkip={true}
                nextLabel="Continue to Knowledge Setup"
                skipLabel="Skip Platform Setup"
              />
            </StepContainer>
            </div>
          )}
          
          {/* Knowledge Step */}
          {currentStep === 2 && (
            <div className="space-y-6">
              {/* Progress Bar */}
              <div className="flex items-center justify-center mb-8">
                <Stepper steps={STEPS} currentStep={currentStep} className="max-w-md" />
              </div>
              
              <StepContainer 
                title="Add Knowledge" 
                description="Give your character knowledge to use in conversations."
              >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5 text-primary" />
                    Knowledge Sources
                  </CardTitle>
                  <CardDescription>
                    Add knowledge from text, URLs, or file uploads. Your character will use this information to provide better responses.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Tabs value={activeKnowledgeTab} onValueChange={setActiveKnowledgeTab}>
                    <TabsList className="grid w-full grid-cols-3">
                      <TabsTrigger value="text">Text Entry</TabsTrigger>
                      <TabsTrigger value="urls">URLs</TabsTrigger>
                      <TabsTrigger value="files">File Upload</TabsTrigger>
                    </TabsList>
                    
                    <TabsContent value="text" className="space-y-4 mt-6">
                      <div className="space-y-2">
                        <Label htmlFor="text-content">Knowledge Content</Label>
                        <Textarea
                          id="text-content"
                          placeholder="Enter knowledge content directly. This could be facts, instructions, background information, or any text your character should know."
                          rows={6}
                          value={textContent}
                          onChange={(e) => setTextContent(e.target.value)}
                        />
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="space-y-2">
                          <Label htmlFor="text-source">Source</Label>
                          <Input
                            id="text-source"
                            placeholder="Source of this knowledge"
                            value={textSource}
                            onChange={(e) => setTextSource(e.target.value)}
                          />
                        </div>
                        
                        <div className="space-y-2">
                          <Label htmlFor="text-tags">Tags</Label>
                          <Input
                            id="text-tags"
                            placeholder="Comma-separated tags"
                            value={textTags}
                            onChange={(e) => setTextTags(e.target.value)}
                          />
                        </div>
                      </div>
                      
                      <div className="space-y-2">
                        <Label>Importance: {textImportance}/10</Label>
                        <Slider
                          value={[textImportance]}
                          onValueChange={(value) => setTextImportance(value[0])}
                          max={10}
                          min={1}
                          step={1}
                          className="w-full"
                        />
                      </div>
                    </TabsContent>
                    
                    <TabsContent value="urls" className="space-y-4 mt-6">
                      <div className="space-y-2">
                        <Label htmlFor="url-input">Add URLs</Label>
                        <div className="flex gap-2">
                          <Input
                            id="url-input"
                            placeholder="Enter URL to extract knowledge from"
                            value={urlInput}
                            onChange={(e) => setUrlInput(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && addUrl()}
                          />
                          <Button onClick={addUrl} disabled={!urlInput.trim()}>
                            <Plus className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                      
                      {urls.length > 0 && (
                        <div className="space-y-2">
                          <Label>Added URLs:</Label>
                          <div className="space-y-2">
                            {urls.map((url, index) => (
                              <div key={index} className="flex items-center justify-between bg-muted p-2 rounded">
                                <span className="text-sm truncate">{url}</span>
                                <Button size="sm" variant="ghost" onClick={() => removeUrl(index)}>
                                  <X className="h-4 w-4" />
                                </Button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </TabsContent>
                    
                    <TabsContent value="files" className="space-y-4 mt-6">
                      <div className="space-y-2">
                        <Label htmlFor="file-upload">Upload Files</Label>
                        <Input
                          id="file-upload"
                          type="file"
                          multiple
                          accept=".pdf,.doc,.docx,.txt,.csv"
                          onChange={handleFileUpload}
                        />
                        <p className="text-xs text-muted-foreground">
                          Supported formats: PDF, DOC, DOCX, TXT, CSV
                        </p>
                      </div>
                      
                      {uploadedFiles.length > 0 && (
                        <div className="space-y-2">
                          <Label>Uploaded Files:</Label>
                          <div className="space-y-2">
                            {uploadedFiles.map((file, index) => (
                              <div key={index} className="flex items-center justify-between bg-muted p-2 rounded">
                                <span className="text-sm">{file.name}</span>
                                <Button size="sm" variant="ghost" onClick={() => removeFile(index)}>
                                  <X className="h-4 w-4" />
                                </Button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </TabsContent>
                    
                    <div className="border-t pt-4 mt-6">
                      <Button 
                        onClick={handleAddKnowledge} 
                        disabled={isLoading || (!textContent.trim() && urls.length === 0 && uploadedFiles.length === 0)}
                        className="w-full"
                      >
                        {isLoading ? (
                          <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Adding Knowledge...</>
                        ) : (
                          <>Add Knowledge to Character</>
                        )}
                      </Button>
                    </div>
                  </Tabs>
                </CardContent>
              </Card>
              
              {knowledgeResults.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Knowledge Processing Results</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      {knowledgeResults.map((result, index) => (
                        <div key={index} className={`flex items-center gap-2 p-2 rounded border ${
                          result.success ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'
                        }`}>
                          {result.success ? (
                            <Check className="h-4 w-4 text-green-500" />
                          ) : (
                            <AlertCircle className="h-4 w-4 text-red-500" />
                          )}
                          <div className="flex-1">
                            <p className="text-sm">{result.message}</p>
                            <p className="text-xs text-muted-foreground">{result.content}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}
              
              <div className="text-center text-sm text-muted-foreground mb-4">
                💡 Add diverse knowledge sources to make your character smarter
              </div>
              
              <StepNavigation
                currentStep={currentStep}
                totalSteps={STEPS.length}
                onNext={handleNext}
                onPrevious={handlePrevious}
                onSkip={handleSkip}
                showSkip={true}
                nextLabel="Continue to Behavior Setup"
                skipLabel="Skip Knowledge Setup"
              />
            </StepContainer>
            </div>
          )}
          
          {/* Behavior Step */}
          {currentStep === 3 && (
            <div className="space-y-6">
              {/* Progress Bar */}
              <div className="flex items-center justify-center mb-8">
                <Stepper steps={STEPS} currentStep={currentStep} className="max-w-md" />
              </div>
              
              <StepContainer 
                title="Create Character Behavior" 
                description="Define how your character behaves on social platforms."
              >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Zap className="h-5 w-5 text-primary" />
                    Behavior Configuration
                  </CardTitle>
                  <CardDescription>
                    Describe how you want your character to behave on social media. Be specific about their posting style, 
                    interaction patterns, and content preferences.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="space-y-2">
                    <Label htmlFor="behavior-prompt">Behavior Description</Label>
                    <Textarea
                      id="behavior-prompt"
                      placeholder="Describe your character's behavior. For example: 'Post 2-3 times daily about crypto and DeFi topics, engage with followers' comments, share market insights, use a professional but friendly tone, include relevant hashtags, and respond to mentions within 2 hours.'"
                      rows={8}
                      value={behaviorPrompt}
                      onChange={(e) => setBehaviorPrompt(e.target.value)}
                    />
                  </div>
                  
                  <Button 
                    onClick={handleCreateBehavior} 
                    disabled={isLoading || !behaviorPrompt.trim()}
                    className="w-full"
                  >
                    {isLoading ? (
                      <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Creating Behavior Plan...</>
                    ) : (
                      <>Create Behavior Plan</>
                    )}
                  </Button>
                </CardContent>
              </Card>
              
              {behaviorResults && (
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Check className="h-5 w-5 text-green-500" />
                      Behavior Plan Created Successfully!
                    </CardTitle>
                    <CardDescription>
                      Your character's behavior plan has been generated based on your description
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div>
                        <h4 className="text-sm font-medium mb-2">Platform: {behaviorResults.platform}</h4>
                        <p className="text-sm text-muted-foreground">{behaviorResults.plan?.global_settings?.prompt_summary}</p>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <h5 className="text-sm font-medium">Activity Level</h5>
                          <p className="text-sm text-muted-foreground">{behaviorResults.plan?.global_settings?.activity_level}</p>
                        </div>
                        <div>
                          <h5 className="text-sm font-medium">Tone</h5>
                          <p className="text-sm text-muted-foreground">{behaviorResults.plan?.global_settings?.tone}</p>
                        </div>
                        <div>
                          <h5 className="text-sm font-medium">Max Posts/Day</h5>
                          <p className="text-sm text-muted-foreground">{behaviorResults.plan?.global_settings?.max_posts_per_day}</p>
                        </div>
                        <div>
                          <h5 className="text-sm font-medium">Response Style</h5>
                          <p className="text-sm text-muted-foreground">{behaviorResults.plan?.global_settings?.response_style}</p>
                        </div>
                      </div>
                      
                      {behaviorResults.plan?.global_settings?.topic_focus && (
                        <div>
                          <h5 className="text-sm font-medium mb-2">Topic Focus</h5>
                          <div className="flex flex-wrap gap-2">
                            {behaviorResults.plan.global_settings.topic_focus.map((topic: string) => (
                              <Badge key={topic} variant="secondary">{topic}</Badge>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              )}
              
              <div className="text-center text-sm text-muted-foreground mb-4">
                💡 Be specific about posting frequency and interaction style
              </div>
              
              <StepNavigation
                currentStep={currentStep}
                totalSteps={STEPS.length}
                onNext={handleNext}
                onPrevious={handlePrevious}
                nextLabel="Review & Complete"
              />
            </StepContainer>
            </div>
          )}
          
          {/* Review Step */}
          {currentStep === 4 && (
            <div className="space-y-6">
              {/* Progress Bar */}
              <div className="flex items-center justify-center mb-8">
                <Stepper steps={STEPS} currentStep={currentStep} className="max-w-md" />
              </div>
              
              <StepContainer 
                title="Review Your Character" 
                description="Review all settings before completing the setup."
              >
                {/* Character Summary */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Brain className="h-5 w-5 text-primary" />
                      Character Overview
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {createdCharacter && (
                      <div className="flex items-center gap-4">
                        <Avatar className="h-16 w-16">
                          <AvatarImage
                            src={`https://api.dicebear.com/7.x/personas/svg?seed=${createdCharacter.name}`}
                            alt={createdCharacter.name}
                          />
                          <AvatarFallback>
                            {createdCharacter.name.substring(0, 2).toUpperCase()}
                          </AvatarFallback>
                        </Avatar>
                        <div className="flex-1">
                          <h3 className="text-lg font-semibold">{createdCharacter.name}</h3>
                          <p className="text-sm text-muted-foreground">
                            {createdCharacter.bio?.occupation} • {createdCharacter.bio?.location}
                          </p>
                          <div className="mt-2 flex gap-2">
                            <Badge variant={createdCharacter.is_public ? "default" : "outline"}>
                              {createdCharacter.is_public ? "Public" : "Private"}
                            </Badge>
                          </div>
                        </div>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setCurrentStep(0)}
                        >
                          Edit Character
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
                
                {/* Platform Connections */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Globe className="h-5 w-5 text-primary" />
                      Platform Connections
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {connectedPlatforms.length > 0 ? (
                      <div className="space-y-3">
                        {connectedPlatforms.map((connection, index) => (
                          <div key={index} className="flex items-center gap-3 p-3 border rounded-lg">
                            <Avatar className="h-8 w-8">
                              <AvatarImage
                                src={connection.accountInfo.profile_image || `https://api.dicebear.com/7.x/personas/svg?seed=${connection.accountInfo.username}`}
                                alt={connection.accountInfo.username}
                              />
                              <AvatarFallback>
                                {connection.platform.display_name.substring(0, 2).toUpperCase()}
                              </AvatarFallback>
                            </Avatar>
                            <div className="flex-1">
                              <div className="text-sm font-medium">@{connection.accountInfo.username}</div>
                              <div className="text-xs text-muted-foreground">{connection.platform.display_name}</div>
                            </div>
                            <Badge variant="secondary" className="text-xs">Connected</Badge>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-center py-4">
                        <p className="text-sm text-muted-foreground">No platforms connected</p>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setCurrentStep(1)}
                          className="mt-2"
                        >
                          Connect Platforms
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
                
                {/* Knowledge Summary */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <FileText className="h-5 w-5 text-primary" />
                      Knowledge Base
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {knowledgeResults.length > 0 ? (
                      <div className="space-y-2">
                        <p className="text-sm text-muted-foreground mb-3">
                          {knowledgeResults.filter(r => r.success).length} knowledge items added successfully
                        </p>
                        {knowledgeResults.slice(0, 3).map((result, index) => (
                          <div key={index} className="flex items-center gap-2 text-sm">
                            <Check className="h-4 w-4 text-green-500" />
                            <span className="truncate">{result.content}</span>
                          </div>
                        ))}
                        {knowledgeResults.length > 3 && (
                          <p className="text-xs text-muted-foreground">+{knowledgeResults.length - 3} more items</p>
                        )}
                      </div>
                    ) : (
                      <div className="text-center py-4">
                        <p className="text-sm text-muted-foreground">No knowledge added</p>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setCurrentStep(2)}
                          className="mt-2"
                        >
                          Add Knowledge
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
                
                {/* Behavior Summary */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Zap className="h-5 w-5 text-primary" />
                      Behavior Plan
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {behaviorResults ? (
                      <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-muted-foreground">Platform:</span>
                            <span className="ml-2 font-medium">{behaviorResults.platform}</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Activity Level:</span>
                            <span className="ml-2 font-medium">{behaviorResults.plan?.global_settings?.activity_level}</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Tone:</span>
                            <span className="ml-2 font-medium">{behaviorResults.plan?.global_settings?.tone}</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Max Posts/Day:</span>
                            <span className="ml-2 font-medium">{behaviorResults.plan?.global_settings?.max_posts_per_day}</span>
                          </div>
                        </div>
                        
                        <div className="flex items-center justify-between pt-3 border-t">
                          <div className="flex items-center gap-2">
                            <div className={`h-2 w-2 rounded-full ${behaviorResults.status === 'running' ? 'bg-green-500' : 'bg-gray-400'}`} />
                            <span className="text-sm text-muted-foreground">
                              Status: {behaviorResults.status === 'running' ? 'Running' : 'Stopped'}
                            </span>
                          </div>
                          {behaviorResults.status !== 'running' && (
                            <Button
                              size="sm"
                              onClick={() => handleStartBehavior(behaviorResults.behavior_id)}
                              disabled={isLoading}
                              className="ml-auto"
                            >
                              {isLoading ? "Starting..." : "Start Behavior"}
                            </Button>
                          )}
                          {behaviorResults.status === 'running' && (
                            <Badge variant="secondary" className="text-green-600">
                              ✓ Active
                            </Badge>
                          )}
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-4">
                        <p className="text-sm text-muted-foreground">No behavior plan created</p>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setCurrentStep(3)}
                          className="mt-2"
                        >
                          Create Behavior
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
                
                <div className="text-center py-4">
                  <div className="text-lg font-medium mb-2">🎉 Your character is ready!</div>
                  <p className="text-sm text-muted-foreground">
                    {behaviorResults?.status === 'running' 
                      ? "Your character is now actively running on connected platforms."
                      : "Review the settings above and start your character's behavior when ready."
                    }
                  </p>
                </div>
                
                <StepNavigation
                  currentStep={currentStep}
                  totalSteps={STEPS.length}
                  onNext={handleComplete}
                  onPrevious={handlePrevious}
                  nextLabel="Complete Setup"
                />
              </StepContainer>
            </div>
          )}
        </div>
      </div>

      {/* Platform Connection Modal */}
      <Dialog open={showPlatformModal} onOpenChange={setShowPlatformModal}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Connect to {selectedPlatform?.display_name}</DialogTitle>
            <DialogDescription>
              Enter the required credentials to connect your character to {selectedPlatform?.display_name}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-6 py-4">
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

            {selectedPlatform && (
              <div className="border rounded-lg p-3 bg-muted/50">
                <h4 className="text-sm font-medium mb-2">Platform Requirements:</h4>
                <div className="space-y-1 text-xs text-muted-foreground">
                  {selectedPlatform.required_credentials.map((cred: any) => (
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
              onClick={() => setShowPlatformModal(false)}
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button
              onClick={handlePlatformConnect}
              disabled={isLoading || !platformCredentials.cookies.trim()}
            >
              {isLoading ? "Connecting..." : "Connect Platform"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}