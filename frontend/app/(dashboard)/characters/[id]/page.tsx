import { CharacterProfile } from "@/components/character-profile"

export default async function CharacterProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  return <CharacterProfile characterId={id} />
}
