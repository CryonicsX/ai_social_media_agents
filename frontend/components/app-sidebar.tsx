"use client"

import * as React from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import {
  Bot,
  Brain,
  Database,
  Gauge,
  LayoutDashboard,
  Share2,
  Users,
  ChevronRight,
  ChevronsUpDown,
  Settings,
  LogOut,
  Wifi,
  WifiOff,
  BarChart3,
} from "lucide-react"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  SidebarRail,
} from "@/components/ui/sidebar"
import { useWebSocket } from "@/contexts/websocket-context"
import { useAuth } from "@/contexts/auth-context"

const data = {
  teams: [
    {
      name: "AgentFlow",
      logo: Bot,
      plan: "Enterprise",
    },
  ],
  navMain: [
    {
      title: "Workspace",
      url: "#",
      icon: LayoutDashboard,
      items: [
        {
          title: "Dashboard",
          url: "/dashboard",
        },
        {
          title: "AI Interface",
          url: "/chat",
        },
        {
          title: "Monitoring",
          url: "/behavior/monitoring",
        },
      ],
    },
    {
      title: "Characters",
      url: "#",
      icon: Users,
      items: [
        {
          title: "All Characters",
          url: "/characters",
        },
        {
          title: "Create Character",
          url: "/characters/create",
        },
        {
          title: "Conversations",
          url: "/characters/conversations",
        },
      ],
    },
    {
      title: "Social Media",
      url: "#",
      icon: Share2,
      items: [
        {
          title: "Platforms",
          url: "/social/platforms",
        },
        {
          title: "Content",
          url: "/social/content",
        },
        {
          title: "Analytics",
          url: "/social/analytics",
        },
      ],
    },
    {
      title: "Behavior",
      url: "#",
      icon: Brain,
      items: [
        {
          title: "Behavior Plans",
          url: "/behavior/plans",
        },
      ],
    },
    {
      title: "Knowledge",
      url: "#",
      icon: Database,
      items: [
        {
          title: "Knowledge Base",
          url: "/knowledge/database",
        },
        {
          title: "Add Knowledge",
          url: "/knowledge/add",
        },
      ],
    },
    {
      title: "Growth",
      url: "#",
      icon: BarChart3,
      items: [
        {
          title: "Overview & Metrics",
          url: "/growth",
        },
        {
          title: "Goals Management",
          url: "/growth/goals",
        },
        {
          title: "Development",
          url: "/growth/development",
        },
      ],
    },
  ],
  projects: [
    {
      name: "System",
      url: "#",
      icon: Gauge,
      items: [
        {
          title: "System Status",
          url: "/system/status",
        },
        {
          title: "Settings",
          url: "/settings",
        },
        {
          title: "Documentation",
          url: "/documentation",
        },
      ],
    },
  ],
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const pathname = usePathname()
  const { isConnected, connectedCount } = useWebSocket()
  const { user, logout } = useAuth()

  const isActive = (url: string) => {
    // Debug logging
    console.log('isActive check:', { url, pathname })
    
    // For exact matches
    if (pathname === url) {
      console.log('Exact match found for:', url)
      return true
    }
    
    // For sub-routes, only match if current path starts with url + "/"
    // BUT only if there's no exact match available in the same section
    const isSubRoute = pathname?.startsWith(url + "/")
    console.log('Sub-route check:', { url, pathname, isSubRoute })
    
    if (isSubRoute) {
      // Find the section this URL belongs to
      const currentSection = data.navMain.find(section => 
        section.items?.some(item => item.url === url)
      )
      
      if (currentSection) {
        // Check if there's an exact match in this section
        const hasExactMatch = currentSection.items?.some(item => item.url === pathname)
        if (hasExactMatch) {
          // If there's an exact match and this URL is not that exact match, don't activate
          console.log('Skipping parent route due to exact match available:', { url, pathname })
          return false
        }
      }
    }
    
    return isSubRoute
  }

  const handleLogout = () => {
    logout()
  }

  // Debug: Log user to console to see what we're getting
  console.log("Sidebar user full object:", user)
  console.log("Sidebar user email specifically:", user?.email)
  console.log("Sidebar user username specifically:", user?.username)
  
  const userDisplayName = user?.username || "No user data"
  const userEmail = user?.email || "No email"
  const userInitials = user?.username 
    ? user.username.split(" ").map((n) => n[0]).join("").toUpperCase() 
    : "?"

  return (
    <Sidebar collapsible="icon" {...props}>
      <SidebarHeader className="p-2">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" className="h-12">
              <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
                <Bot className="size-4" />
              </div>
              <div className="grid flex-1 text-left text-sm leading-tight">
                <span className="truncate font-semibold">AgentFlow</span>
                <span className="truncate text-xs">Enterprise</span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent className="px-2">
        <SidebarGroup>
          <SidebarGroupLabel>Platform</SidebarGroupLabel>
          <SidebarMenu>
            {data.navMain.map((item) => (
              <Collapsible
                key={item.title}
                asChild
                defaultOpen={item.items?.some((subItem) => {
                  const active = isActive(subItem.url)
                  console.log('defaultOpen check for', item.title, ':', { subItem: subItem.url, active })
                  return active
                })}
                className="group/collapsible"
              >
                <SidebarMenuItem>
                  <CollapsibleTrigger asChild>
                    <SidebarMenuButton tooltip={item.title}>
                      {item.icon && <item.icon />}
                      <span>{item.title}</span>
                      <ChevronRight className="ml-auto transition-transform duration-200 group-data-[state=open]/collapsible:rotate-90" />
                    </SidebarMenuButton>
                  </CollapsibleTrigger>
                  <CollapsibleContent>
                    <SidebarMenuSub>
                      {item.items?.map((subItem) => (
                        <SidebarMenuSubItem key={subItem.title}>
                          <SidebarMenuSubButton 
                            asChild
                            isActive={isActive(subItem.url)}
                          >
                            <Link href={subItem.url}>
                              <span>{subItem.title}</span>
                            </Link>
                          </SidebarMenuSubButton>
                        </SidebarMenuSubItem>
                      ))}
                    </SidebarMenuSub>
                  </CollapsibleContent>
                </SidebarMenuItem>
              </Collapsible>
            ))}
          </SidebarMenu>
        </SidebarGroup>
        <SidebarGroup className="group-data-[collapsible=icon]:hidden">
          <SidebarGroupLabel>Projects</SidebarGroupLabel>
          <SidebarMenu>
            {data.projects.map((item) => (
              <Collapsible
                key={item.name}
                asChild
                defaultOpen={item.items?.some((subItem) =>
                  isActive(subItem.url)
                )}
                className="group/collapsible"
              >
                <SidebarMenuItem>
                  <CollapsibleTrigger asChild>
                    <SidebarMenuButton tooltip={item.name}>
                      {item.icon && <item.icon />}
                      <span>{item.name}</span>
                      <ChevronRight className="ml-auto transition-transform duration-200 group-data-[state=open]/collapsible:rotate-90" />
                    </SidebarMenuButton>
                  </CollapsibleTrigger>
                  <CollapsibleContent>
                    <SidebarMenuSub>
                      {item.items?.map((subItem) => (
                        <SidebarMenuSubItem key={subItem.title}>
                          <SidebarMenuSubButton 
                            asChild
                            isActive={isActive(subItem.url)}
                          >
                            <Link href={subItem.url}>
                              <span>{subItem.title}</span>
                            </Link>
                          </SidebarMenuSubButton>
                        </SidebarMenuSubItem>
                      ))}
                    </SidebarMenuSub>
                  </CollapsibleContent>
                </SidebarMenuItem>
              </Collapsible>
            ))}
          </SidebarMenu>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter className="p-2 mt-auto">
        <SidebarMenu>
          {/* WebSocket Status */}
          <SidebarMenuItem>
            <SidebarMenuButton size="sm">
              {isConnected ? (
                <Wifi className="h-4 w-4 text-green-500" />
              ) : (
                <WifiOff className="h-4 w-4 text-red-500" />
              )}
              <span className="text-xs">
                {isConnected ? `Connected (${connectedCount})` : 'Disconnected'}
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>
          
          <SidebarMenuItem>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <SidebarMenuButton
                  size="lg"
                  className="data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
                >
                  <Avatar className="h-8 w-8 rounded-lg">
                    <AvatarImage
                      src="/placeholder-user.jpg"
                      alt={userDisplayName}
                    />
                    <AvatarFallback className="rounded-lg bg-primary text-primary-foreground">
                      {userInitials}
                    </AvatarFallback>
                  </Avatar>
                  <div className="grid flex-1 text-left text-sm leading-tight">
                    <span className="truncate font-semibold">
                      {userDisplayName}
                    </span>
                    <span className="truncate text-xs">
                      {userEmail}
                    </span>
                  </div>
                  <ChevronsUpDown className="ml-auto size-4" />
                </SidebarMenuButton>
              </DropdownMenuTrigger>
              <DropdownMenuContent
                className="w-[--radix-dropdown-menu-trigger-width] min-w-56 rounded-lg"
                side="bottom"
                align="end"
                sideOffset={4}
              >
                <DropdownMenuLabel className="p-0 font-normal">
                  <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
                    <Avatar className="h-8 w-8 rounded-lg">
                      <AvatarImage
                        src="/placeholder-user.jpg"
                        alt={userDisplayName}
                      />
                      <AvatarFallback className="rounded-lg bg-primary text-primary-foreground">
                        {userInitials}
                      </AvatarFallback>
                    </Avatar>
                    <div className="grid flex-1 text-left text-sm leading-tight">
                      <span className="truncate font-semibold">
                        {userDisplayName}
                      </span>
                      <span className="truncate text-xs">
                        {userEmail}
                      </span>
                    </div>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem>
                  <Settings className="mr-2 h-4 w-4" />
                  Account Settings
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout}>
                  <LogOut className="mr-2 h-4 w-4" />
                  Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}