import { Skeleton } from "@/components/ui/skeleton"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

export default function BehaviorMonitoringLoading() {
  return (
    <div className="flex flex-col w-full">
      <header className="flex items-center h-14 px-4 border-b lg:h-[60px] lg:px-6">
        <Skeleton className="h-6 w-32" />
        <div className="ml-auto flex items-center gap-2">
          <Skeleton className="h-8 w-24" />
          <Skeleton className="h-8 w-24" />
          <Skeleton className="h-8 w-8" />
        </div>
      </header>

      <div className="flex-1 p-4 md:p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div>
            <Skeleton className="h-8 w-64 mb-2" />
            <Skeleton className="h-4 w-96" />
          </div>

          <Tabs defaultValue="events">
            <TabsList>
              <TabsTrigger value="events">Events</TabsTrigger>
              <TabsTrigger value="characters">Character Activity</TabsTrigger>
            </TabsList>

            <TabsContent value="events" className="space-y-6">
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <Skeleton className="h-6 w-40 mb-2" />
                      <Skeleton className="h-4 w-24" />
                    </div>
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <Skeleton className="h-9 w-[200px]" />
                      <Skeleton className="h-9 w-[150px]" />
                      <Skeleton className="h-9 w-[150px]" />
                      <Skeleton className="h-9 w-[130px]" />
                      <Skeleton className="h-9 w-[120px]" />
                      <Skeleton className="h-9 w-[100px]" />
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="rounded-md border p-4">
                    <div className="space-y-4">
                      {Array.from({ length: 5 }).map((_, index) => (
                        <div key={index} className="flex gap-4">
                          <Skeleton className="h-6 w-[180px]" />
                          <Skeleton className="h-6 w-[150px]" />
                          <Skeleton className="h-6 w-[180px]" />
                          <Skeleton className="h-6 w-[100px]" />
                          <Skeleton className="h-6 flex-1" />
                          <Skeleton className="h-6 w-[80px]" />
                        </div>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="characters" className="space-y-6">
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <Skeleton className="h-6 w-40 mb-2" />
                      <Skeleton className="h-4 w-56" />
                    </div>
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <Skeleton className="h-8 w-24" />
                      <Skeleton className="h-8 w-24" />
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="rounded-md border p-4">
                    <div className="space-y-4">
                      {Array.from({ length: 3 }).map((_, index) => (
                        <div key={index} className="flex gap-4">
                          <Skeleton className="h-8 w-[200px]" />
                          <Skeleton className="h-8 w-[120px]" />
                          <Skeleton className="h-8 w-[120px]" />
                          <Skeleton className="h-8 w-[150px]" />
                          <Skeleton className="h-8 w-[180px]" />
                          <Skeleton className="h-8 w-[80px]" />
                        </div>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}
