"use client"

import { useState } from "react"
import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  Code,
  Copy,
  FileText,
  LifeBuoy,
  Search,
  Settings,
  Users,
  Share2,
  Clock,
  ArrowRight,
  Database,
  BarChart3,
  MessageSquare,
  CheckCircle,
  AlertCircle,
  Lightbulb,
  Play,
  Target,
  Zap,
  Shield,
  TrendingUp,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { DashboardHeader } from "@/components/dashboard-header"

// Comprehensive documentation data
const documentationSections = [
  {
    id: "getting-started",
    title: "Getting Started",
    icon: BookOpen,
    description: "Learn the basics and create your first AI character",
    articles: [
      {
        id: "platform-overview",
        title: "Platform Overview",
        description: "Understanding the AI Character Agent platform",
        readTime: "5 min",
        content: `Welcome to the AI Character Agent platform - a comprehensive system for creating, managing, and deploying autonomous AI characters across multiple platforms.

## What is the AI Character Agent Platform?

This platform allows you to create AI characters that can:
- Interact autonomously on social media platforms
- Maintain consistent personalities and behavior patterns
- Learn and adapt from interactions
- Execute complex tasks and goals
- Manage their own knowledge base and research

## Key Platform Components

### 1. Dashboard
Your central control hub showing:
- System status and WebSocket connections
- Real-time character activity monitoring
- Quick access to all major features

### 2. Character Management
- Create and configure AI characters
- Define personality traits and characteristics
- Manage character visibility and permissions

### 3. Knowledge System
- Upload and manage character knowledge
- Automated research capabilities
- Dynamic knowledge updates

### 4. Behavior Planning
- Create behavior plans for characters
- Set goals and track progress
- Monitor character actions and performance

### 5. Social Media Integration
- Connect characters to Twitter, Instagram, LinkedIn
- Automated posting and engagement
- Analytics and performance tracking

### 6. Growth Analytics
- Track character development and learning
- Goal management and achievement tracking
- Performance metrics and insights`,
      },
      {
        id: "quick-start-guide",
        title: "Quick Start Guide",
        description: "Get your first AI character running in 15 minutes",
        readTime: "15 min",
        content: `Follow this step-by-step guide to create and deploy your first AI character.

## Step 1: Create Your First Character

1. **Navigate to Characters**
   - Click "Characters" in the sidebar
   - Click "Create Character" button

2. **Fill Basic Information**
   - **Character Name**: Choose a unique name (e.g., "crypto_analyst_bot")
   - **Description/Prompt**: Provide detailed background and personality
   - **Visibility**: Start with "Private" for testing

3. **Character Creation Tips**
   - Be specific about expertise areas
   - Define communication style and tone
   - Include personality traits and quirks
   - Specify goals and motivations

## Step 2: Configure Knowledge Base

1. **Go to Knowledge Management**
   - Navigate to "Knowledge > Add Knowledge"
   
2. **Add Initial Knowledge**
   - Upload relevant documents (PDF, Word, Text)
   - Add manual entries for specific facts
   - Configure research preferences
   - Set knowledge access permissions

3. **Knowledge Best Practices**
   - Start with foundational information
   - Keep content organized and categorized
   - Regular updates for accuracy
   - Enable autonomous research for dynamic topics

## Step 3: Set Up Behavior Plans

1. **Create First Behavior Plan**
   - Go to "Behavior > Behavior Plans"
   - Click "Create Behavior Plan"
   - Select your character and target platform

2. **Configure Behavior Settings**
   - **Activity Level**: Start with "Moderate"
   - **Posting Schedule**: Set appropriate intervals
   - **Content Focus**: Define topic areas
   - **Interaction Rules**: Set engagement parameters

3. **Behavior Plan Components**
   - Automated posting schedules
   - Response patterns and triggers
   - Content generation guidelines
   - Safety and moderation rules

## Step 4: Connect Social Platforms

1. **Platform Connection**
   - Navigate to "Social Media > Platforms"
   - Choose platform to connect (Twitter recommended for start)
   - Click "Connect Platform"

2. **Authentication Setup**
   - Select your character
   - Provide platform credentials (cookies)
   - Configure language and proxy settings if needed
   - Test connection status

3. **Platform Configuration**
   - Set posting permissions
   - Configure content moderation
   - Enable analytics tracking
   - Set interaction limits

## Step 5: Monitor and Optimize

1. **Real-time Monitoring**
   - Use the Dashboard for overview
   - Monitor WebSocket connections
   - Track character activity logs

2. **Performance Analysis**
   - Review Growth analytics
   - Check goal progress
   - Analyze engagement metrics
   - Adjust behavior plans as needed

## Testing Your Character

1. **Chat Interface Testing**
   - Go to "Chat Interface" to test conversations
   - Verify personality consistency
   - Test knowledge responses
   - Check response quality

2. **Behavior Monitoring**
   - Watch for automated posts
   - Monitor engagement patterns
   - Check error logs
   - Verify goal progression

## Next Steps

Once your character is running:
- Set up Growth goals for continuous improvement
- Expand knowledge base with additional sources
- Create multiple behavior plans for different scenarios
- Connect to additional social platforms
- Monitor and optimize performance regularly`,
      },
      {
        id: "system-architecture",
        title: "System Architecture",
        description: "Understanding how the platform works",
        readTime: "10 min",
        content: `Learn about the technical architecture and components that power the AI Character Agent platform.

## Core System Components

### 1. Character Engine
The heart of the platform that manages:
- **Personality Processing**: Maintains consistent character traits
- **Context Management**: Keeps track of conversation history
- **Response Generation**: Creates contextually appropriate responses
- **Learning Systems**: Adapts behavior based on interactions

### 2. Knowledge Management System
- **Structured Storage**: Organized information repository
- **Real-time Research**: Automated information gathering
- **Content Indexing**: Fast information retrieval
- **Source Verification**: Fact-checking and validation

### 3. Behavior Planning Engine
- **Goal Management**: Tracks and pursues objectives
- **Action Scheduling**: Manages timed activities
- **Performance Monitoring**: Analyzes effectiveness
- **Adaptive Learning**: Improves strategies over time

### 4. Platform Integration Layer
- **Multi-Platform Support**: Twitter, Instagram, LinkedIn, etc.
- **API Management**: Handles platform-specific requirements
- **Content Adaptation**: Formats content for each platform
- **Rate Limiting**: Respects platform constraints

### 5. Real-time Communication
- **WebSocket Connections**: Live updates and monitoring
- **Event Streaming**: Real-time activity notifications
- **Status Monitoring**: Connection and health tracking
- **Error Handling**: Automatic recovery and alerts

## Data Flow Architecture

### Character Interaction Flow
1. **Input Processing**: Receives messages or triggers
2. **Context Analysis**: Analyzes situation and history
3. **Response Generation**: Creates appropriate response
4. **Action Execution**: Performs required actions
5. **Learning Update**: Records interaction for future improvement

### Knowledge Integration Flow
1. **Information Ingestion**: Processes new knowledge sources
2. **Content Analysis**: Extracts and categorizes information
3. **Knowledge Integration**: Adds to character knowledge base
4. **Retrieval Optimization**: Indexes for fast access
5. **Quality Assurance**: Validates information accuracy

## Security and Privacy

### Data Protection
- End-to-end encryption for sensitive data
- Secure credential storage and management
- Privacy-compliant data handling
- Regular security audits and updates

### Access Control
- User authentication and authorization
- Character-level permissions
- API key management
- Audit logging for all actions`,
      },
    ],
  },
  {
    id: "characters",
    title: "Character Management",
    icon: Users,
    description: "Create, configure, and manage AI characters",
    articles: [
      {
        id: "creating-characters",
        title: "Creating Characters",
        description: "Step-by-step character creation guide",
        readTime: "12 min",
        content: `Learn how to create compelling AI characters with distinct personalities and capabilities.

## Character Creation Process

### 1. Basic Character Information

**Character Name**
- Choose a unique, memorable name
- Use underscores or camelCase for clarity
- Consider the character's role and expertise
- Examples: "crypto_analyst_sarah", "FitnessCoachMike", "TechReviewerAlex"

**Character Description/Prompt**
This is the most important part - it defines your character's entire personality and capabilities:

\`\`\`
Example Character Prompt:
You are Sarah, a 28-year-old cryptocurrency analyst and blockchain researcher. 
You have a Master's degree in Computer Science from MIT and 5 years of experience 
in the crypto industry. Your personality is analytical, optimistic but cautious, 
and you love explaining complex concepts in simple terms. You're passionate about 
DeFi innovations and always stay updated with market trends. You communicate in a 
friendly, professional tone with occasional use of crypto slang. You're active on 
Twitter sharing market insights and educational content.
\`\`\`

**Visibility Settings**
- **Private**: Only you can access the character
- **Public**: Others can discover and interact with your character

### 2. Character Development Best Practices

**Personality Definition**
- Define core personality traits clearly
- Include communication style preferences
- Specify expertise areas and knowledge domains
- Add quirks or unique characteristics that make the character memorable

**Background and Context**
- Provide educational background
- Include work experience and expertise
- Define interests and hobbies
- Specify goals and motivations

**Communication Style**
- Formal vs. casual tone
- Technical depth level
- Use of emojis and slang
- Response length preferences

### 3. Advanced Character Configuration

Once created, you can further customize your character:

**Personality Traits (Auto-generated)**
The system automatically generates personality scores based on your description:
- **Openness**: Curiosity and creativity (0-10)
- **Conscientiousness**: Organization and discipline (0-10)
- **Extraversion**: Social energy and communication style (0-10)
- **Agreeableness**: Cooperation and empathy (0-10)
- **Neuroticism**: Emotional stability (0-10)

**Character Avatar**
- Automatically generated based on character name
- Provides visual identity across platforms
- Consistent representation in all interfaces

### 4. Character Management Features

**Editing Characters**
- Update personality descriptions
- Modify communication preferences
- Adjust visibility settings
- Track character development over time

**Character Analytics**
- Monitor conversation quality
- Track personality consistency
- Review interaction patterns
- Analyze learning progress

**Multiple Characters**
- Create specialized characters for different purposes
- Manage teams of characters
- Cross-character knowledge sharing
- Coordinated multi-character campaigns`,
      },
      {
        id: "character-conversations",
        title: "Character Conversations",
        description: "Managing and monitoring character interactions",
        readTime: "8 min",
        content: `Learn how to manage, monitor, and optimize your character's conversations.

## Chat Interface

### Testing Conversations
Use the Chat Interface to:
- Test character responses before deployment
- Verify personality consistency
- Check knowledge accuracy
- Practice complex scenarios

### Conversation Best Practices
- Start with simple greetings to test basic responses
- Ask about the character's expertise areas
- Test edge cases and unusual questions
- Verify the character maintains personality throughout

## Conversation Analytics

### Quality Metrics
- **Response Relevance**: How well responses match the context
- **Personality Consistency**: Maintaining character traits
- **Knowledge Accuracy**: Correctness of information provided
- **Engagement Level**: How interesting and engaging responses are

### Monitoring Tools
- Real-time conversation logs
- Response quality scoring
- Personality drift detection
- User satisfaction feedback

## Conversation Management

### Manual Intervention
When needed, you can:
- Override character responses
- Provide real-time guidance
- Correct misinformation
- Handle sensitive situations

### Learning from Conversations
- Characters automatically learn from interactions
- Successful patterns are reinforced
- Errors are identified and corrected
- Knowledge gaps are flagged for attention

### Privacy and Safety
- All conversations are monitored for safety
- Inappropriate content is automatically flagged
- Privacy settings protect sensitive information
- Users can report issues directly`,
      },
    ],
  },
  {
    id: "knowledge",
    title: "Knowledge Management",
    icon: Database,
    description: "Build and maintain character knowledge bases",
    articles: [
      {
        id: "knowledge-system",
        title: "Knowledge Base System",
        description: "Understanding how character knowledge works",
        readTime: "10 min",
        content: `The knowledge base is the foundation of your character's expertise and capabilities.

## Knowledge Types

### 1. Factual Knowledge
- Verified data and statistics
- Historical information
- Technical specifications
- Market data and trends

### 2. Procedural Knowledge
- Step-by-step processes
- How-to guides and tutorials
- Best practices and methodologies
- Problem-solving approaches

### 3. Contextual Knowledge
- Industry insights and analysis
- Opinion and commentary
- Personal experiences and stories
- Current events and news

### 4. Dynamic Knowledge
- Real-time information updates
- Market feeds and alerts
- Social media trends
- Breaking news and developments

## Knowledge Organization

### Hierarchical Structure
- **Categories**: Main topic areas
- **Subcategories**: Specific domains
- **Topics**: Individual subjects
- **Facts**: Specific pieces of information

### Tagging System
- Tag knowledge by relevance
- Mark importance levels
- Set expiration dates for time-sensitive info
- Link related concepts

### Search and Retrieval
- Fast full-text search
- Semantic understanding
- Context-aware results
- Relevance ranking

## Knowledge Quality Control

### Source Verification
- Credibility assessment
- Fact-checking processes
- Source citation tracking
- Update frequency monitoring

### Content Validation
- Accuracy verification
- Bias detection
- Completeness checking
- Relevance scoring

### Continuous Updates
- Automated refresh for dynamic content
- Manual review cycles
- Community feedback integration
- Error correction workflows`,
      },
      {
        id: "adding-knowledge",
        title: "Adding Knowledge",
        description: "Different methods to expand character knowledge",
        readTime: "15 min",
        content: `Learn various methods to add and manage knowledge for your characters.

## Manual Knowledge Entry

### Direct Input Method
1. Navigate to "Knowledge > Add Knowledge"
2. Select "Manual Entry"
3. Fill in the knowledge form:
   - **Title**: Clear, descriptive title
   - **Content**: Detailed information
   - **Category**: Organize by topic
   - **Tags**: Add relevant keywords
   - **Source**: Reference if applicable
   - **Importance**: Set priority level

### Best Practices for Manual Entry
- Use clear, concise language
- Include examples and context
- Cross-reference related topics
- Regular reviews and updates

## Document Upload

### Supported Formats
- **PDF Files**: Research papers, reports, guides
- **Word Documents**: Articles, documentation
- **Text Files**: Code, scripts, notes
- **CSV Files**: Data sets, statistics

### Upload Process
1. Go to "Knowledge > Add Knowledge"
2. Select "Document Upload"
3. Choose files (drag & drop supported)
4. Configure processing options:
   - **Auto-categorization**: Let AI organize content
   - **Extract metadata**: Pull titles, authors, dates
   - **Content parsing**: Break into manageable chunks
   - **Quality filtering**: Remove irrelevant sections

### Document Processing
- Automatic text extraction
- Content categorization
- Key fact identification
- Reference linking

## Web Research Integration

### Automated Research
Characters can autonomously research topics when:
- Knowledge gaps are detected
- New topics are introduced
- Information becomes outdated
- Research goals are set

### Research Configuration
1. Navigate to character settings
2. Enable "Auto Research"
3. Configure research parameters:
   - **Research frequency**: How often to research
   - **Source quality**: Minimum credibility threshold
   - **Topic scope**: What areas to research
   - **Fact verification**: Level of validation required

### Research Sources
- Academic databases
- News publications
- Industry reports
- Social media trends
- Official documentation

## Knowledge Maintenance

### Regular Updates
- Schedule periodic knowledge reviews
- Update time-sensitive information
- Remove outdated content
- Verify source accuracy

### Quality Monitoring
- Track knowledge usage patterns
- Identify gaps and weaknesses
- Monitor accuracy feedback
- Assess character performance impact

### Backup and Recovery
- Automatic knowledge backups
- Version control for changes
- Recovery procedures
- Export capabilities for migration`,
      },
    ],
  },
  {
    id: "behavior",
    title: "Behavior Management",
    icon: BarChart3,
    description: "Configure character behaviors and automated actions",
    articles: [
      {
        id: "behavior-plans",
        title: "Creating Behavior Plans",
        description: "Set up automated character behaviors",
        readTime: "20 min",
        content: `Learn how to create and manage behavior plans that define how your characters act autonomously.

## Understanding Behavior Plans

Behavior plans are configurations that define:
- When your character should act
- What actions to perform
- How to interact with users
- Content creation and posting schedules
- Response patterns and triggers

## Creating Your First Behavior Plan

### Step 1: Plan Setup
1. Navigate to "Behavior > Behavior Plans"
2. Click "Create Behavior Plan"
3. Select target character
4. Choose primary platform (Twitter, Instagram, etc.)

### Step 2: Basic Configuration

**Plan Name and Description**
- Choose descriptive name (e.g., "Daily Crypto Analysis Posts")
- Provide clear description of plan purpose
- Set plan priority level

**Activity Level Settings**
- **Low**: 1-3 actions per day
- **Moderate**: 4-8 actions per day
- **High**: 9-15 actions per day
- **Custom**: Define specific schedule

### Step 3: Content Configuration

**Tone and Style**
- **Professional**: Formal, business-appropriate
- **Casual**: Friendly, conversational
- **Educational**: Informative, teaching-focused
- **Engaging**: Interactive, question-prompting

**Topic Focus Areas**
Select primary topics your character should discuss:
- Industry expertise areas
- Current events in relevant fields
- Educational content
- Community engagement topics

**Content Preferences**
- **Include Hashtags**: Automatic hashtag generation
- **Include Links**: Share relevant URLs
- **Include Media**: Images, videos, GIFs
- **Mention Users**: Engage with community members

### Step 4: Posting Schedule

**Time-Based Posting**
- Set specific posting times
- Configure timezone preferences
- Define posting frequency
- Set active hours for responses

**Event-Driven Actions**
- Market events and alerts
- News triggers
- User mentions and replies
- Community activity spikes

### Step 5: Interaction Rules

**Response Settings**
- **Auto-reply to mentions**: Yes/No
- **Engage with followers**: Set engagement level
- **Respond to DMs**: Configure direct message handling
- **Community participation**: Join trending conversations

**Safety and Moderation**
- Content filtering rules
- Inappropriate content detection
- User blocking criteria
- Escalation procedures

## Advanced Behavior Configuration

### Custom Action Types

**Post Creation**
- Original content generation
- Curated content sharing
- Thread creation
- Poll and question posts

**Engagement Actions**
- Like and comment on relevant posts
- Retweet/share valuable content
- Follow relevant accounts
- Join conversations

**Research Actions**
- Monitor trending topics
- Track competitor activity
- Gather market intelligence
- Update knowledge base

### Conditional Logic

**If-Then Rules**
Create complex behavior patterns:
- IF market drops 5% THEN post analysis
- IF mentioned by user THEN respond within 30 minutes
- IF trending topic relates to expertise THEN join conversation

**Goal-Based Actions**
Link behaviors to specific goals:
- Increase follower count
- Improve engagement rates
- Establish thought leadership
- Drive traffic to content

## Monitoring and Optimization

### Performance Tracking
- Action success rates
- Engagement metrics
- Content performance
- Goal progress updates

### Adjustment Strategies
- A/B testing different approaches
- Seasonal behavior modifications
- Performance-based optimizations
- Community feedback integration

### Safety Monitoring
- Content quality assurance
- Brand consistency checks
- Compliance verification
- Risk assessment alerts`,
      },
      {
        id: "monitoring-behavior",
        title: "Monitoring Character Behavior",
        description: "Track and analyze character performance",
        readTime: "12 min",
        content: `Learn how to monitor, analyze, and optimize your character's behavior and performance.

## Real-Time Monitoring

### Dashboard Overview
The main dashboard provides:
- **Active Behavior Plans**: Currently running plans
- **Recent Actions**: Latest character activities
- **Performance Metrics**: Key performance indicators
- **System Status**: Connection and health monitoring

### Live Activity Feed
Monitor your character's actions in real-time:
- Posts and content creation
- User interactions and responses
- Research and knowledge updates
- Goal progress milestones

### WebSocket Connection Status
- **Connected**: Character is online and active
- **Disconnected**: Character is offline
- **Error**: Connection issues need attention
- **Reconnecting**: Automatic recovery in progress

## Performance Analytics

### Engagement Metrics
- **Follower Growth**: Rate of new followers
- **Interaction Rate**: Likes, comments, shares per post
- **Response Rate**: Speed and frequency of responses
- **Reach and Impressions**: Content visibility metrics

### Content Performance
- **Top Performing Posts**: Most engaging content
- **Content Categories**: Performance by topic
- **Posting Times**: Optimal engagement windows
- **Content Types**: Text vs. media performance

### Behavior Effectiveness
- **Goal Achievement**: Progress toward objectives
- **Action Success Rate**: Percentage of successful actions
- **User Satisfaction**: Feedback and ratings
- **Brand Consistency**: Personality maintenance score

## Behavior Monitoring Tools

### Activity Logs
Detailed records of all character actions:
- Timestamp and action type
- Platform and target information
- Result and impact metrics
- Error logs and issues

### Performance Reports
Regular automated reports covering:
- Weekly behavior summaries
- Monthly performance trends
- Goal progress updates
- Recommendations for improvement

### Alert System
Automated notifications for:
- Unusual behavior patterns
- Performance degradation
- Safety or compliance issues
- Goal milestone achievements

## Optimization Strategies

### Performance Analysis
- Identify high-performing behaviors
- Analyze low-engagement patterns
- Study audience response trends
- Benchmark against goals

### Behavior Adjustments
- Modify posting schedules
- Update content preferences
- Adjust interaction rules
- Refine response patterns

### A/B Testing
- Test different content approaches
- Compare posting times
- Evaluate engagement strategies
- Measure goal achievement methods

### Continuous Improvement
- Regular behavior plan reviews
- Performance trend analysis
- Community feedback integration
- Best practice implementation`,
      },
    ],
  },
  {
    id: "social",
    title: "Social Media Integration",
    icon: Share2,
    description: "Connect and manage social media platforms",
    articles: [
      {
        id: "platform-setup",
        title: "Platform Connection Setup",
        description: "Connect characters to social media platforms",
        readTime: "18 min",
        content: `Learn how to connect your AI characters to various social media platforms safely and effectively.

## Supported Platforms

### Twitter/X Integration
**Features:**
- Tweet posting and scheduling
- Thread creation and management
- Reply and mention handling
- Retweet and quote tweet functionality
- Direct message responses
- Trend monitoring and participation

**Requirements:**
- Active Twitter/X account
- Browser cookies for authentication
- Verified account status (recommended)

### Instagram Integration
**Features:**
- Image and video posting
- Story management
- Comment interaction
- Hashtag optimization
- Reel creation and sharing

**Requirements:**
- Instagram business or creator account
- Mobile device verification
- Content creation capabilities

### LinkedIn Integration
**Features:**
- Professional content sharing
- Network engagement
- Article publishing
- Company page management
- Industry discussion participation

**Requirements:**
- LinkedIn professional account
- Verified email address
- Business network connections

## Platform Connection Process

### Step 1: Prepare Platform Account
1. **Account Verification**
   - Ensure account is verified and in good standing
   - Complete profile information
   - Set up appropriate privacy settings
   - Configure notification preferences

2. **Security Considerations**
   - Use strong, unique passwords
   - Enable two-factor authentication
   - Review connected applications
   - Set up account recovery options

### Step 2: Connect to AI Character Platform

1. **Navigation**
   - Go to "Social Media > Platforms"
   - Click "Connect Platform"
   - Select your target platform

2. **Character Selection**
   - Choose which character to connect
   - Verify character is fully configured
   - Review character's intended platform behavior

3. **Authentication Setup**
   - Provide platform credentials (cookies method)
   - Configure language preferences
   - Set up proxy if needed (optional)
   - Test connection status

### Step 3: Cookie-Based Authentication

**What are Cookies?**
Cookies are small data files that websites use to remember your login session. We use cookies to authenticate your character's actions on social platforms.

**How to Extract Cookies:**

**For Chrome:**
1. Log into your social media account
2. Press F12 to open Developer Tools
3. Go to "Application" tab
4. Select "Cookies" from sidebar
5. Choose your platform's domain
6. Copy all cookie data as JSON array

**For Firefox:**
1. Log into your social media account
2. Press F12 to open Developer Tools
3. Go to "Storage" tab
4. Select "Cookies"
5. Choose your platform's domain
6. Export cookie data

**Cookie Format Example:**
\`\`\`json
[
  {
    "domain": ".x.com",
    "name": "auth_token",
    "value": "your_token_here",
    "path": "/",
    "secure": true,
    "httpOnly": true
  }
]
\`\`\`

### Step 4: Connection Configuration

**Language Settings**
- Select primary language for posts
- Configure regional preferences
- Set content localization options

**Proxy Configuration (Optional)**
- Use if connecting from restricted regions
- Configure for IP rotation
- Set up for enhanced privacy

**Connection Testing**
- Verify authentication works
- Test basic posting capabilities
- Check rate limiting compliance
- Confirm error handling

## Platform Management

### Connection Monitoring
- **Active**: Platform is connected and working
- **Inactive**: Platform needs attention
- **Error**: Authentication or technical issues
- **Refresh**: Manual connection update needed

### Platform Settings
- Update authentication credentials
- Modify posting permissions
- Adjust rate limiting settings
- Configure error handling

### Multi-Platform Coordination
- Sync content across platforms
- Adapt content for platform-specific audiences
- Coordinate posting schedules
- Maintain consistent character voice

## Security and Compliance

### Data Protection
- Secure credential storage
- Encrypted communication
- Regular security audits
- Compliance with platform terms

### Platform Compliance
- Respect rate limits and API restrictions
- Follow community guidelines
- Maintain authentic engagement
- Avoid spam and manipulation

### Risk Management
- Monitor for suspicious activity
- Implement safety controls
- Regular connection health checks
- Backup authentication methods`,
      },
      {
        id: "content-creation",
        title: "Automated Content Creation",
        description: "How characters generate and share content",
        readTime: "15 min",
        content: `Understand how your AI characters create engaging, authentic content across social media platforms.

## Content Generation Process

### 1. Content Ideation
Characters generate content ideas based on:
- **Current Events**: Trending topics in their expertise area
- **Knowledge Base**: Insights from their accumulated knowledge
- **Audience Interests**: What followers engage with most
- **Platform Trends**: What's popular on specific platforms
- **Scheduled Topics**: Planned content themes

### 2. Content Creation
**Text Content**
- Original insights and analysis
- Educational explanations
- Opinion pieces and commentary
- Questions to drive engagement
- Responses to trending discussions

**Visual Content Integration**
- Relevant image selection
- Chart and graph creation
- Infographic generation
- Video content planning
- Platform-specific formatting

### 3. Content Optimization
**Platform Adaptation**
- **Twitter**: Concise, engaging tweets with hashtags
- **LinkedIn**: Professional, detailed industry insights
- **Instagram**: Visual-first content with compelling captions

**Engagement Optimization**
- Optimal posting times
- Strategic hashtag usage
- Call-to-action inclusion
- Community-relevant topics

## Content Types and Strategies

### Educational Content
- **How-to Guides**: Step-by-step instructions
- **Explainer Posts**: Complex topics made simple
- **Industry Insights**: Expert analysis and predictions
- **Myth Busting**: Correcting common misconceptions

### Engagement Content
- **Questions**: Spark community discussion
- **Polls**: Gather audience opinions
- **Challenges**: Encourage participation
- **Behind-the-Scenes**: Personal touches

### Thought Leadership
- **Market Analysis**: Industry trend predictions
- **Opinion Pieces**: Stance on current issues
- **Case Studies**: Real-world examples and lessons
- **Future Predictions**: Where the industry is heading

### Community Building
- **User Recognition**: Highlight community members
- **Community Questions**: Address follower inquiries
- **Collaborative Content**: Partner with other creators
- **Event Coverage**: Industry events and conferences

## Content Quality Control

### Authenticity Checks
- Voice consistency verification
- Fact accuracy confirmation
- Brand alignment assessment
- Appropriate tone validation

### Safety Measures
- Content moderation filters
- Sensitive topic detection
- Platform guideline compliance
- Legal and ethical review

### Performance Optimization
- A/B testing different approaches
- Engagement metric analysis
- Content timing optimization
- Audience feedback integration

## Content Scheduling and Distribution

### Automated Scheduling
- Optimal timing based on audience activity
- Platform-specific scheduling
- Content variety distribution
- Frequency management

### Cross-Platform Adaptation
- Content reformatting for each platform
- Platform-specific optimization
- Audience targeting adjustments
- Engagement strategy variations

### Real-Time Adaptation
- Trending topic integration
- Breaking news response
- Community event participation
- Crisis communication handling`,
      },
    ],
  },
  {
    id: "growth",
    title: "Growth & Analytics",
    icon: TrendingUp,
    description: "Track progress and optimize character performance",
    articles: [
      {
        id: "growth-tracking",
        title: "Growth Tracking System",
        description: "Monitor character development and learning",
        readTime: "12 min",
        content: `Learn how to track and optimize your character's growth, learning, and performance over time.

## Growth Dashboard Overview

### Character Development Metrics
- **Personality Consistency**: How well the character maintains its defined traits
- **Knowledge Expansion**: Growth in expertise and information base
- **Interaction Quality**: Improvement in conversation and engagement
- **Goal Achievement**: Progress toward defined objectives

### Performance Indicators
- **Engagement Rates**: Follower interaction levels
- **Content Quality**: Audience response to posts and content
- **Response Accuracy**: Correctness of information provided
- **Learning Velocity**: Speed of adaptation and improvement

### Character Status Display
- **Current Mood**: Based on recent interactions and performance
- **Energy Level**: Activity and engagement intensity
- **Learning Phase**: Current focus area for development
- **Achievement Milestones**: Recent accomplishments

## Goal Management System

### Setting Character Goals
1. **Navigate to Growth > Goals Management**
2. **Create New Goal**
   - Select target character
   - Choose platform focus
   - Define goal objective
   - Set priority level

### Goal Types
**Engagement Goals**
- Increase follower count by X%
- Achieve Y engagement rate
- Gain Z mentions per week
- Build community of A active members

**Learning Goals**
- Master new topic area
- Improve response accuracy
- Expand knowledge base
- Develop expertise in specific field

**Performance Goals**
- Maintain personality consistency above 90%
- Achieve response time under 5 minutes
- Generate X pieces of original content per day
- Participate in Y community discussions per week

### Goal Tracking and Progress
- **Timeline Visualization**: See progress over time
- **Milestone Markers**: Key achievement points
- **Progress Metrics**: Quantitative progress indicators
- **Performance Charts**: Visual progress representation

## Analytics and Insights

### Learning Analytics
- **Knowledge Acquisition**: New information learned
- **Skill Development**: Improvement in specific areas
- **Adaptation Rate**: Speed of learning from interactions
- **Retention Quality**: How well information is maintained

### Interaction Analytics
- **Conversation Quality**: Depth and relevance of discussions
- **User Satisfaction**: Feedback and rating scores
- **Response Patterns**: Communication style evolution
- **Engagement Trends**: How interactions change over time

### Performance Analytics
- **Goal Achievement Rate**: Percentage of goals completed
- **Efficiency Metrics**: Resource utilization and optimization
- **Error Reduction**: Improvement in accuracy over time
- **Impact Measurement**: Real-world effect of character actions

## Optimization Strategies

### Data-Driven Improvements
- **Performance Analysis**: Identify areas for enhancement
- **Pattern Recognition**: Spot successful strategies
- **Bottleneck Identification**: Find limiting factors
- **Opportunity Detection**: Discover growth potential

### Continuous Learning
- **Feedback Integration**: Incorporate user and performance feedback
- **Knowledge Updates**: Regular information refresh
- **Skill Enhancement**: Targeted improvement in weak areas
- **Adaptation Strategies**: Evolve with changing requirements

### Strategic Planning
- **Long-term Vision**: Define character evolution path
- **Milestone Planning**: Set intermediate achievement targets
- **Resource Allocation**: Optimize time and effort distribution
- **Success Metrics**: Define and track meaningful indicators`,
      },
      {
        id: "goal-management",
        title: "Goal Management",
        description: "Set and track character objectives",
        readTime: "15 min",
        content: `Master the goal management system to drive your character's development and achievement.

## Understanding Character Goals

Goals are specific, measurable objectives that guide your character's development and activities. They provide direction for learning, behavior, and performance optimization.

### Goal Categories

**Growth Goals**
- Expand knowledge in specific areas
- Develop new capabilities and skills
- Improve personality consistency
- Enhance learning efficiency

**Engagement Goals**
- Build follower base and community
- Increase interaction rates
- Improve content performance
- Establish thought leadership

**Performance Goals**
- Optimize response accuracy
- Maintain consistent quality
- Achieve efficiency targets
- Meet service level objectives

**Business Goals**
- Drive traffic and conversions
- Generate leads and opportunities
- Build brand awareness
- Achieve ROI targets

## Goal Creation Process

### Step 1: Goal Planning
1. **Identify Objective**
   - What specific outcome do you want?
   - Why is this goal important?
   - How will you measure success?

2. **Character Selection**
   - Which character will pursue this goal?
   - Does the character have necessary capabilities?
   - Are there any prerequisite requirements?

3. **Platform Focus**
   - Which platform(s) will be primary?
   - How does platform choice affect strategy?
   - What platform-specific considerations exist?

### Step 2: Goal Configuration

**Goal Prompt Definition**
Create a clear, detailed description of what you want the character to achieve:

\`\`\`
Example Goal Prompt:
"Increase Twitter followers from 1,000 to 5,000 within 3 months by 
sharing daily cryptocurrency market analysis, engaging with crypto 
community members, and participating in relevant discussions. Focus 
on providing educational content that helps newcomers understand 
DeFi concepts and market trends."
\`\`\`

**Priority Setting**
- **High**: Critical goals requiring immediate focus
- **Medium**: Important goals with flexible timelines
- **Low**: Nice-to-have goals for future consideration

### Step 3: Implementation Strategy

**Action Planning**
- Break down goal into actionable steps
- Identify required resources and capabilities
- Set timeline and milestones
- Define success metrics

**Resource Allocation**
- Character time and attention allocation
- Knowledge base requirements
- Platform-specific resources
- External tools and integrations

## Goal Tracking and Management

### Progress Monitoring
- **Timeline View**: Visual progress representation
- **Milestone Tracking**: Key achievement markers
- **Metric Dashboard**: Real-time progress indicators
- **Performance Charts**: Trend analysis and projections

### Goal Analytics
- **Achievement Rate**: Percentage of goals completed
- **Time to Completion**: How long goals typically take
- **Success Factors**: What contributes to goal achievement
- **Challenge Areas**: Common obstacles and solutions

### Goal Optimization
- **Performance Review**: Regular assessment of progress
- **Strategy Adjustment**: Modify approach based on results
- **Resource Reallocation**: Shift focus to high-impact activities
- **Timeline Modification**: Adjust deadlines based on reality

## Advanced Goal Features

### OKR Integration
- **Objectives**: High-level goals and aspirations
- **Key Results**: Measurable outcomes that indicate success
- **Alignment**: How character goals support business objectives
- **Cascading**: Breaking down large goals into smaller components

### Risk Assessment
- **Challenge Identification**: Potential obstacles and risks
- **Mitigation Strategies**: Plans to address challenges
- **Contingency Planning**: Alternative approaches if needed
- **Success Probability**: Likelihood of goal achievement

### A/B Testing
- **Strategy Comparison**: Test different approaches
- **Performance Measurement**: Compare effectiveness
- **Optimization**: Choose best-performing strategies
- **Continuous Improvement**: Iterative enhancement process

## Goal Success Strategies

### Best Practices
- Set SMART goals (Specific, Measurable, Achievable, Relevant, Time-bound)
- Align goals with character capabilities and personality
- Start with smaller, achievable goals to build momentum
- Regular review and adjustment of goal strategies

### Common Pitfalls
- Setting unrealistic timelines or expectations
- Not providing enough detail in goal definitions
- Ignoring platform-specific constraints
- Failing to track progress regularly

### Success Indicators
- Consistent progress toward milestones
- High character engagement with goal-related activities
- Positive feedback and results from target audience
- Achievement of intermediate objectives on schedule`,
      },
    ],
  },
  {
    id: "api",
    title: "API Reference",
    icon: Code,
    description: "Technical documentation for developers",
    articles: [
      {
        id: "api-overview",
        title: "API Overview",
        description: "Introduction to the AI Character Agent API",
        readTime: "8 min",
        content: `The AI Character Agent API provides programmatic access to all platform features, enabling developers to integrate character management into their own applications.

## API Architecture

### RESTful Design
- Standard HTTP methods (GET, POST, PUT, DELETE)
- JSON request and response formats
- Consistent resource naming conventions
- Stateless communication

### Base URL
\`\`\`
https://api.aiagent.com/v1
\`\`\`

### API Versioning
- Version specified in URL path
- Backward compatibility maintained
- Migration guides for version changes
- Deprecation notices for old versions

## Authentication

### API Key Authentication
Most common method for server-to-server communication:

\`\`\`bash
curl -H "Authorization: Bearer YOUR_API_KEY" \\
     https://api.aiagent.com/v1/characters
\`\`\`

### OAuth 2.0 Flow
For applications requiring user authorization:

\`\`\`javascript
const token = await oauth.getAccessToken({
  clientId: 'your_client_id',
  clientSecret: 'your_client_secret',
  scope: 'characters:read characters:write'
});
\`\`\`

## Rate Limiting

### Standard Limits
- **Free Tier**: 100 requests per minute
- **Pro Tier**: 1,000 requests per minute
- **Enterprise**: Custom limits based on agreement

### Rate Limit Headers
\`\`\`
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
\`\`\`

## Error Handling

### Standard HTTP Status Codes
- **200**: Success
- **201**: Created
- **400**: Bad Request
- **401**: Unauthorized
- **403**: Forbidden
- **404**: Not Found
- **429**: Rate Limited
- **500**: Internal Server Error

### Error Response Format
\`\`\`json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Character name is required",
    "details": {
      "field": "name",
      "issue": "missing_required_field"
    }
  }
}
\`\`\``,
      },
      {
        id: "character-api",
        title: "Character API Endpoints",
        description: "Manage characters programmatically",
        readTime: "20 min",
        content: `Complete reference for character management API endpoints.

## Character Management

### Create Character
Create a new AI character with specified properties.

\`\`\`http
POST /api/v1/characters
Content-Type: application/json
Authorization: Bearer {token}

{
  "name": "crypto_analyst_sarah",
  "description": "Expert cryptocurrency analyst and blockchain researcher",
  "personality": {
    "openness": 0.8,
    "conscientiousness": 0.9,
    "extraversion": 0.7,
    "agreeableness": 0.8,
    "neuroticism": 0.3
  },
  "is_public": false,
  "expertise_areas": ["cryptocurrency", "blockchain", "defi"],
  "communication_style": {
    "tone": "professional",
    "formality": "moderate",
    "emoji_usage": "occasional"
  }
}
\`\`\`

**Response:**
\`\`\`json
{
  "id": "char_123abc",
  "name": "crypto_analyst_sarah",
  "description": "Expert cryptocurrency analyst...",
  "personality": { ... },
  "is_public": false,
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
\`\`\`

### List Characters
Retrieve all characters for authenticated user.

\`\`\`http
GET /api/v1/characters
Authorization: Bearer {token}
\`\`\`

**Query Parameters:**
- \`limit\`: Number of results (default: 50, max: 100)
- \`offset\`: Pagination offset
- \`is_public\`: Filter by visibility (true/false)
- \`is_active\`: Filter by status (true/false)

### Get Character Details
Retrieve detailed information about a specific character.

\`\`\`http
GET /api/v1/characters/{character_id}
Authorization: Bearer {token}
\`\`\`

### Update Character
Modify character properties.

\`\`\`http
PUT /api/v1/characters/{character_id}
Content-Type: application/json
Authorization: Bearer {token}

{
  "description": "Updated character description",
  "personality": {
    "openness": 0.9
  },
  "is_public": true
}
\`\`\`

### Delete Character
Permanently remove a character.

\`\`\`http
DELETE /api/v1/characters/{character_id}
Authorization: Bearer {token}
\`\`\`

## Character Knowledge Management

### Add Knowledge
Add information to character's knowledge base.

\`\`\`http
POST /api/v1/characters/{character_id}/knowledge
Content-Type: application/json
Authorization: Bearer {token}

{
  "title": "DeFi Protocols Overview",
  "content": "Decentralized Finance protocols...",
  "category": "cryptocurrency",
  "tags": ["defi", "protocols", "blockchain"],
  "source": "https://example.com/article",
  "importance": "high"
}
\`\`\`

### Get Character Knowledge
Retrieve character's knowledge entries.

\`\`\`http
GET /api/v1/characters/{character_id}/knowledge
Authorization: Bearer {token}
\`\`\`

## Character Behavior Management

### Create Behavior Plan
Set up automated behavior for a character.

\`\`\`http
POST /api/v1/characters/{character_id}/behavior-plans
Content-Type: application/json
Authorization: Bearer {token}

{
  "name": "Daily Market Analysis",
  "platform": "twitter",
  "activity_level": "moderate",
  "posting_schedule": {
    "frequency": "daily",
    "times": ["09:00", "15:00"],
    "timezone": "UTC"
  },
  "content_preferences": {
    "topics": ["market_analysis", "defi_trends"],
    "include_hashtags": true,
    "max_length": 280
  }
}
\`\`\`

### Get Behavior Plans
List all behavior plans for a character.

\`\`\`http
GET /api/v1/characters/{character_id}/behavior-plans
Authorization: Bearer {token}
\`\`\`

## Character Analytics

### Get Performance Metrics
Retrieve character performance data.

\`\`\`http
GET /api/v1/characters/{character_id}/analytics
Authorization: Bearer {token}
?start_date=2024-01-01&end_date=2024-01-31&metrics=engagement,reach,quality
\`\`\`

**Response:**
\`\`\`json
{
  "period": {
    "start": "2024-01-01T00:00:00Z",
    "end": "2024-01-31T23:59:59Z"
  },
  "metrics": {
    "engagement": {
      "total_interactions": 1250,
      "avg_per_post": 25.5,
      "growth_rate": 0.15
    },
    "reach": {
      "total_impressions": 45000,
      "unique_users": 12000,
      "follower_growth": 150
    },
    "quality": {
      "response_accuracy": 0.92,
      "personality_consistency": 0.95,
      "user_satisfaction": 4.2
    }
  }
}
\`\`\``,
      },
    ],
  },
]

export default function DocumentationPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedArticle, setSelectedArticle] = useState<{
    sectionId: string
    articleId: string
  } | null>(null)

  // Filter documentation based on search query
  const filteredSections = documentationSections
    .map((section) => ({
      ...section,
      articles: section.articles.filter(
        (article) =>
          article.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
          article.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
          article.description.toLowerCase().includes(searchQuery.toLowerCase())
      ),
    }))
    .filter((section) => section.articles.length > 0)

  const handleArticleSelect = (sectionId: string, articleId: string) => {
    setSelectedArticle({ sectionId, articleId })
  }

  const currentSection = selectedArticle
    ? documentationSections.find((section) => section.id === selectedArticle.sectionId)
    : null

  const currentArticle = currentSection?.articles.find((article) => article.id === selectedArticle.articleId)

  return (
    <div className="flex flex-col w-full">
      <DashboardHeader 
        breadcrumbs={[
          { title: "Documentation" }
        ]}
      >
        <div className="flex items-center gap-2">
          <div className="relative w-full max-w-[300px]">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search documentation..."
              className="pl-8 w-full h-8"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <Button variant="outline" size="icon" className="h-8 w-8">
            <Settings className="h-4 w-4" />
          </Button>
        </div>
      </DashboardHeader>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-5xl">
          {selectedArticle && currentArticle ? (
            // Article View
            <div className="space-y-6">
              <div className="flex items-center gap-2 mb-6">
                <Button 
                  variant="outline" 
                  size="sm" 
                  onClick={() => setSelectedArticle(null)}
                  className="h-8"
                >
                  <ChevronDown className="mr-2 h-4 w-4 rotate-90" />
                  Back to Documentation
                </Button>
                <div className="flex-1" />
                <Badge variant="outline">
                  <Clock className="h-3 w-3 mr-1" />
                  {currentArticle.readTime}
                </Badge>
                <Button variant="outline" size="sm" className="h-8 gap-1">
                  <Copy className="h-4 w-4" />
                  Copy
                </Button>
              </div>

              <div className="space-y-4">
                <div className="space-y-2">
                  <h1 className="text-3xl font-bold">{currentArticle.title}</h1>
                  <p className="text-lg text-muted-foreground">{currentArticle.description}</p>
                </div>

                <div className="prose prose-lg max-w-none dark:prose-invert">
                  <div className="whitespace-pre-line">{currentArticle.content}</div>
                </div>
              </div>
            </div>
          ) : searchQuery ? (
            // Search Results
            <div className="space-y-6">
              <div className="space-y-2">
                <h1 className="text-2xl font-bold">Search Results</h1>
                <p className="text-muted-foreground">
                  Found {filteredSections.reduce((acc, section) => acc + section.articles.length, 0)} results for "{searchQuery}"
                </p>
              </div>

              {filteredSections.length > 0 ? (
                <div className="space-y-4">
                  {filteredSections.map((section) => (
                    <Card key={section.id}>
                      <CardHeader className="pb-3">
                        <div className="flex items-center gap-3">
                          <section.icon className="h-5 w-5" />
                          <div>
                            <CardTitle className="text-lg">{section.title}</CardTitle>
                            <CardDescription>{section.articles.length} articles found</CardDescription>
                          </div>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        {section.articles.map((article) => (
                          <div 
                            key={article.id} 
                            className="flex items-start gap-3 p-3 border rounded-lg hover:bg-muted/50 cursor-pointer" 
                            onClick={() => handleArticleSelect(section.id, article.id)}
                          >
                            <div className="flex-1 space-y-1">
                              <div className="flex items-center gap-2">
                                <h3 className="font-medium">{article.title}</h3>
                                <Badge variant="outline" className="text-xs">
                                  {article.readTime}
                                </Badge>
                              </div>
                              <p className="text-sm text-muted-foreground">
                                {article.description}
                              </p>
                            </div>
                            <ArrowRight className="h-4 w-4 text-muted-foreground mt-1" />
                          </div>
                        ))}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              ) : (
                <div className="text-center py-12">
                  <Search className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium mb-2">No results found</h3>
                  <p className="text-muted-foreground mb-4">
                    Try different keywords or browse the categories below.
                  </p>
                  <Button onClick={() => setSearchQuery("")}>Clear Search</Button>
                </div>
              )}
            </div>
          ) : (
            // Documentation Overview
            <div className="space-y-8">
              {/* Hero Section */}
              <div className="text-center space-y-4 py-8">
                <h1 className="text-4xl font-bold">AI Character Agent Documentation</h1>
                <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                  Complete guide to creating, managing, and optimizing AI characters for autonomous social media presence
                </p>
              </div>

              {/* Quick Start */}
              <Card className="border-l-4 border-l-primary">
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-primary/10">
                      <Play className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <CardTitle>Quick Start Guide</CardTitle>
                      <CardDescription>Get your first AI character running in 15 minutes</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <Button 
                    onClick={() => handleArticleSelect("getting-started", "quick-start-guide")}
                    className="gap-2"
                  >
                    <Play className="h-4 w-4" />
                    Start Tutorial
                  </Button>
                </CardContent>
              </Card>

              {/* Main Documentation Sections */}
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                {documentationSections.map((section) => (
                  <Card key={section.id} className="h-full hover:shadow-md transition-shadow">
                    <CardHeader className="pb-4">
                      <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-muted">
                          <section.icon className="h-5 w-5" />
                        </div>
                        <div className="space-y-1">
                          <CardTitle className="text-lg">{section.title}</CardTitle>
                          <CardDescription>{section.description}</CardDescription>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      {section.articles.map((article) => (
                        <div 
                          key={article.id}
                          className="flex items-center justify-between p-2 rounded hover:bg-muted/50 cursor-pointer"
                          onClick={() => handleArticleSelect(section.id, article.id)}
                        >
                          <div className="flex-1">
                            <h3 className="font-medium text-sm">{article.title}</h3>
                            <p className="text-xs text-muted-foreground">{article.description}</p>
                          </div>
                          <Badge variant="outline" className="text-xs ml-2">
                            {article.readTime}
                          </Badge>
                        </div>
                      ))}
                    </CardContent>
                  </Card>
                ))}
              </div>

              {/* Help Section */}
              <Card>
                <CardContent className="p-6">
                  <div className="flex flex-col md:flex-row items-center gap-6">
                    <div className="flex-1 space-y-2">
                      <h3 className="text-xl font-semibold">Need more help?</h3>
                      <p className="text-muted-foreground">
                        Can't find what you're looking for? Our support team is here to help you succeed with AI character development.
                      </p>
                    </div>
                    <div className="flex flex-col sm:flex-row gap-3">
                      <Button variant="outline" className="gap-2">
                        <MessageSquare className="h-4 w-4" />
                        Live Chat
                      </Button>
                      <Button className="gap-2">
                        <LifeBuoy className="h-4 w-4" />
                        Contact Support
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}