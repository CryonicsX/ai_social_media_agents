import { ArrowLeft, Calendar, Clock, Edit, MoreHorizontal, Play, Plus, Share2, Trash2 } from "lucide-react"
import Link from "next/link"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Progress } from "@/components/ui/progress"

export default function PlanDetailPage({ params }: { params: { id: string } }) {
  // Normally you would fetch this data from an API, for now we're using static data
  const plan = {
    id: params.id,
    title: `Plan ${params.id.replace("plan-", "#")}`,
    description: "This plan ensures the character regularly shares content on Twitter.",
    status: "active",
    progress: 65,
    createdAt: "2023-05-15T10:30:00Z",
    updatedAt: "2023-05-20T14:45:00Z",
    character: {
      id: "char-1",
      name: "Tech Expert",
      avatar: "/placeholder.svg?height=40&width=40",
    },
    tasks: [
      {
        id: "task-1",
        title: "Daily tweeting",
        description: "Share at least 2 tweets every day",
        status: "completed",
        dueDate: "2023-05-25T23:59:59Z",
      },
      {
        id: "task-2",
        title: "Weekly trend analysis",
        description: "Analyze and report on weekly technology trends",
        status: "in-progress",
        dueDate: "2023-05-30T23:59:59Z",
      },
      {
        id: "task-3",
        title: "Follower engagement",
        description: "Respond to follower questions and engage with the community",
        status: "pending",
        dueDate: "2023-06-05T23:59:59Z",
      },
    ],
    logs: [
      {
        id: "log-1",
        action: "Plan created",
        timestamp: "2023-05-15T10:30:00Z",
        user: "System",
      },
      {
        id: "log-2",
        action: "Task completed: Daily tweeting",
        timestamp: "2023-05-18T15:20:00Z",
        user: "Tech Expert",
      },
      {
        id: "log-3",
        action: "Plan updated",
        timestamp: "2023-05-20T14:45:00Z",
        user: "Admin",
      },
    ],
  }

  return (
    <div className="flex flex-col h-full">
      <header className="flex h-14 lg:h-[60px] items-center gap-4 border-b bg-muted/40 px-6">
        <Link href="/behavior/plans" className="flex items-center gap-2 font-medium">
          <ArrowLeft className="h-4 w-4" />
          <span>Plans</span>
        </Link>
        <h1 className="font-semibold text-lg">{plan.title}</h1>
        <Badge variant={plan.status === "active" ? "default" : "outline"} className="ml-2">
          {plan.status === "active" ? "Active" : "Inactive"}
        </Badge>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="outline" size="sm" className="h-8">
            <Play className="mr-2 h-4 w-4" />
            Run
          </Button>
          <Button variant="outline" size="sm" className="h-8">
            <Edit className="mr-2 h-4 w-4" />
            Edit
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
                <Share2 className="mr-2 h-4 w-4" />
                <span>Share</span>
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Calendar className="mr-2 h-4 w-4" />
                <span>Add to Calendar</span>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-destructive">
                <Trash2 className="mr-2 h-4 w-4" />
                <span>Delete</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>
      <div className="flex-1 overflow-auto p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Plan Details</CardTitle>
                <CardDescription>Basic information and progress of this plan</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="text-sm font-medium">Description</div>
                  <div className="text-sm text-muted-foreground">{plan.description}</div>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">Progress</span>
                    <span className="text-muted-foreground">{plan.progress}%</span>
                  </div>
                  <Progress value={plan.progress} className="h-2" />
                </div>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div className="space-y-1">
                    <div className="font-medium">Created Date</div>
                    <div className="text-muted-foreground">
                      {new Date(plan.createdAt).toLocaleDateString("en-US", {
                        day: "numeric",
                        month: "long",
                        year: "numeric",
                      })}
                    </div>
                  </div>
                  <div className="space-y-1">
                    <div className="font-medium">Last Updated</div>
                    <div className="text-muted-foreground">
                      {new Date(plan.updatedAt).toLocaleDateString("en-US", {
                        day: "numeric",
                        month: "long",
                        year: "numeric",
                      })}
                    </div>
                  </div>
                </div>
              </CardContent>
              <CardFooter>
                <div className="flex items-center gap-2">
                  <Avatar className="h-8 w-8">
                    <AvatarFallback>{plan.character.name.substring(0, 2).toUpperCase()}</AvatarFallback>
                  </Avatar>
                  <div className="text-sm">
                    <div className="font-medium">{plan.character.name}</div>
                    <div className="text-muted-foreground">Character</div>
                  </div>
                </div>
              </CardFooter>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Tasks</CardTitle>
                <CardDescription>Tasks and their statuses in this plan</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {plan.tasks.map((task) => (
                  <div key={task.id} className="space-y-2 rounded-lg border p-3">
                    <div className="flex items-center justify-between">
                      <div className="font-medium">{task.title}</div>
                      <Badge
                        variant={
                          task.status === "completed"
                            ? "default"
                            : task.status === "in-progress"
                              ? "secondary"
                              : "outline"
                        }
                      >
                        {task.status === "completed"
                          ? "Completed"
                          : task.status === "in-progress"
                            ? "In Progress"
                            : "Pending"}
                      </Badge>
                    </div>
                    <div className="text-sm text-muted-foreground">{task.description}</div>
                    <div className="flex items-center text-xs text-muted-foreground">
                      <Clock className="mr-1 h-3 w-3" />
                      <span>
                        Due Date:{" "}
                        {new Date(task.dueDate).toLocaleDateString("en-US", {
                          day: "numeric",
                          month: "long",
                          year: "numeric",
                        })}
                      </span>
                    </div>
                  </div>
                ))}
              </CardContent>
              <CardFooter>
                <Button variant="outline" className="w-full">
                  <Plus className="mr-2 h-4 w-4" />
                  Add New Task
                </Button>
              </CardFooter>
            </Card>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Activity Log</CardTitle>
              <CardDescription>All activities related to this plan</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {plan.logs.map((log) => (
                  <div key={log.id} className="flex items-start gap-4 text-sm">
                    <div className="min-w-24 text-muted-foreground">
                      {new Date(log.timestamp).toLocaleDateString("en-US", {
                        day: "numeric",
                        month: "short",
                      })}{" "}
                      {new Date(log.timestamp).toLocaleTimeString("en-US", {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </div>
                    <div className="flex-1">
                      <div className="font-medium">{log.action}</div>
                      <div className="text-muted-foreground">By: {log.user}</div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
