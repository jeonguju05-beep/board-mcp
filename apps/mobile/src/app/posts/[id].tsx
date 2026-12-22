import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEffect, useState } from 'react';
import { Alert, KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { api, ApiError, type Demo } from '../../api';
import { Markdown, openLink } from '../../markdown';
import { Button, Failed, Field, Loading, s, Tag, useAdmin } from '../../ui';

const viewed = new Set<number>(); // 앱을 켠 동안 글마다 한 번만 센다

function FileVideo({ src }: { src: string }) {
  const player = useVideoPlayer(src);
  return <VideoView player={player} style={{ width: '100%', aspectRatio: 16 / 9, borderRadius: 8, backgroundColor: '#000' }} contentFit="contain" accessibilityLabel="데모 영상" />;
}

const DemoVideo = ({ demo, url }: { demo: Demo; url: string }) =>
  demo.kind === 'video' ? <FileVideo src={demo.src} /> : <Button label="데모 영상 보기 ↗" onPress={() => openLink(url)} />;

export default function PostScreen() {
  const id = Number(useLocalSearchParams<{ id: string }>().id);
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const qc = useQueryClient();
  const admin = useAdmin();
  const [author, setAuthor] = useState('');
  const [content, setContent] = useState('');
  const post = useQuery({ queryKey: ['post', id], queryFn: () => api.post(id) });
  const loaded = post.isSuccess;
  useEffect(() => {
    if (!loaded || viewed.has(id)) return;
    viewed.add(id);
    api.view(id).catch(() => {});
  }, [id, loaded]);

  const comment = useMutation({
    mutationFn: () => api.comment(id, content, author),
    onSuccess: () => {
      setContent('');
      qc.invalidateQueries({ queryKey: ['post', id] });
      qc.invalidateQueries({ queryKey: ['posts'] });
    },
  });
  const remove = useMutation({
    mutationFn: () => api.remove(id),
    onSuccess: () => {
      router.back();
      qc.invalidateQueries({ queryKey: ['posts'] });
      qc.invalidateQueries({ queryKey: ['skills'] });
    },
    onError: (e) => Alert.alert('삭제하지 못했습니다', e.message),
  });

  if (post.isPending) return <Loading />;
  if (post.isError) return <Failed message={post.error.message} retry={post.refetch} />;
  const p = post.data;
  const commentError = comment.error instanceof ApiError ? (Object.values(comment.error.errors)[0] ?? comment.error.message) : undefined;

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding" keyboardVerticalOffset={insets.top + 56}>
      <Stack.Screen options={{ title: p.title }} />
      <ScrollView contentContainerStyle={{ padding: 16, gap: 16, paddingBottom: insets.bottom + 24 }} keyboardShouldPersistTaps="handled">
        <View style={s.card}>
          <Text style={s.h1} accessibilityRole="header">{p.title}</Text>
          <Text style={s.muted}>{p.author} · {p.created_at.slice(0, 10)} · 조회 {p.views}</Text>
          <View style={s.row}>
            <Button kind="primary" label="배포 사이트 ↗" onPress={() => openLink(p.deploy_url)} />
            <Button label="GitHub ↗" onPress={() => openLink(p.github_url)} />
          </View>
          <DemoVideo demo={p.demo} url={p.demo_url} />
          <View style={s.row}>{p.skills.map((k) => <Tag key={k} label={k} />)}</View>
        </View>
        <View style={s.card}><Markdown>{p.description}</Markdown></View>
        {admin && (
          <View style={s.row}>
            <Button label="수정" onPress={() => router.push({ pathname: '/editor', params: { id } })} />
            <Button
              kind="danger"
              label="삭제"
              disabled={remove.isPending}
              onPress={() => Alert.alert('이 글을 삭제할까요?', '댓글도 함께 삭제됩니다.', [
                { text: '취소', style: 'cancel' },
                { text: '삭제', style: 'destructive', onPress: () => remove.mutate() },
              ])}
            />
          </View>
        )}
        <View style={s.card}>
          <Text style={s.h2} accessibilityRole="header">댓글 {p.comments.length}</Text>
          {p.comments.map((c) => (
            <View key={c.id} style={{ gap: 2 }}>
              <Text style={s.label}>{c.author} <Text style={s.muted}>{c.created_at.slice(0, 16)}</Text></Text>
              <Markdown>{c.content}</Markdown>
            </View>
          ))}
          <Field label="이름" value={author} onChangeText={setAuthor} maxLength={30} placeholder="비우면 익명" />
          <Field label="댓글" value={content} onChangeText={setContent} maxLength={2000} multiline error={commentError} style={{ minHeight: 80, textAlignVertical: 'top' }} />
          <Button kind="primary" label="댓글 등록" disabled={!content.trim() || comment.isPending} onPress={() => comment.mutate()} />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
