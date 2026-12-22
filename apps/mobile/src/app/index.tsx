import { keepPreviousData, useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { Stack, useRouter } from 'expo-router';
import { useState } from 'react';
import { FlatList, Pressable, RefreshControl, ScrollView, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { api, logout, type PostSummary } from '../api';
import { Button, color, Failed, Loading, s, Tag, useAdmin } from '../ui';

function Card({ post, onSkill }: { post: PostSummary; onSkill: (s: string) => void }) {
  const router = useRouter();
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${post.title}, ${post.author}`}
      style={({ pressed }) => [s.card, pressed && { opacity: 0.7 }]}
      onPress={() => router.push({ pathname: '/posts/[id]', params: { id: post.id } })}
    >
      <View>
        <Text style={s.h2}>{post.title}</Text>
        <Text style={s.muted}>by {post.author}</Text>
      </View>
      <Text style={s.body} numberOfLines={3}>{post.description}</Text>
      <View style={s.row}>{post.skills.slice(0, 6).map((k) => <Tag key={k} label={k} onPress={() => onSkill(k)} />)}</View>
      <Text style={s.muted}>조회 {post.views} · 댓글 {post.comment_count}</Text>
    </Pressable>
  );
}

export default function Home() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const qc = useQueryClient();
  const admin = useAdmin();
  const [text, setText] = useState('');
  const [q, setQ] = useState('');
  const [skill, setSkill] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const skills = useQuery({ queryKey: ['skills'], queryFn: api.skills });
  const list = useInfiniteQuery({
    queryKey: ['posts', q, skill],
    queryFn: ({ pageParam }) => api.posts(pageParam, q, skill),
    initialPageParam: 1,
    getNextPageParam: (last) => (last.page * last.per_page < last.total ? last.page + 1 : undefined),
    placeholderData: keepPreviousData,
  });
  // 페이지를 넘기는 사이 새 글이 올라오면 같은 글이 두 번 올 수 있어 id로 거른다
  const posts = [...new Map(list.data?.pages.flatMap((p) => p.posts).map((p) => [p.id, p])).values()];

  const refresh = async () => {
    setRefreshing(true);
    await Promise.all([list.refetch(), skills.refetch()]);
    setRefreshing(false);
  };

  return (
    <>
      <Stack.Screen
        options={{
          headerRight: () => (
            <Pressable
              accessibilityRole="button"
              hitSlop={12}
              onPress={async () => {
                if (!admin) return router.push('/login');
                await logout();
                qc.invalidateQueries({ queryKey: ['me'] });
              }}
            >
              <Text style={{ color: color.accent, fontSize: 15 }}>{admin ? '로그아웃' : '관리자'}</Text>
            </Pressable>
          ),
        }}
      />
      <View style={{ paddingHorizontal: 16, paddingVertical: 10, gap: 10 }}>
        <TextInput
          style={s.input}
          value={text}
          onChangeText={(v) => { setText(v); if (!v) setQ(''); }}
          onSubmitEditing={() => setQ(text.trim())}
          returnKeyType="search"
          placeholder="이름·설명·기술·저자 검색"
          placeholderTextColor="#9ca3af"
          accessibilityLabel="검색"
        />
        {!!skills.data?.length && (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }} keyboardShouldPersistTaps="handled">
            <Tag label="전체" on={!skill} onPress={() => setSkill('')} />
            {skills.data.map((k) => (
              <Tag key={k.skill} label={k.skill} count={k.count} on={k.skill.toLowerCase() === skill.toLowerCase()} onPress={() => setSkill(k.skill)} />
            ))}
          </ScrollView>
        )}
      </View>
      <FlatList
        data={posts}
        keyExtractor={(p) => String(p.id)}
        renderItem={({ item }) => <Card post={item} onSkill={setSkill} />}
        contentContainerStyle={{ padding: 16, paddingTop: 4, gap: 12, paddingBottom: insets.bottom + (admin ? 88 : 16) }}
        keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} />}
        onEndReached={() => list.hasNextPage && !list.isFetchingNextPage && list.fetchNextPage()}
        ListEmptyComponent={
          list.isPending ? <Loading />
          : list.isError ? <Failed message={list.error.message} retry={list.refetch} />
          : <Failed message={q || skill ? '조건에 맞는 서비스가 없습니다.' : '아직 소개된 서비스가 없습니다.'} />
        }
        ListFooterComponent={list.isFetchingNextPage ? <Loading /> : undefined}
      />
      {admin && (
        <View style={{ position: 'absolute', right: 16, bottom: insets.bottom + 16 }}>
          <Button kind="primary" label="+ 서비스 등록" onPress={() => router.push('/editor')} />
        </View>
      )}
    </>
  );
}
