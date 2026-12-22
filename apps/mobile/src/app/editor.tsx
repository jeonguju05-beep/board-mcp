import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { KeyboardAvoidingView, ScrollView, Text, type TextInputProps } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { api, ApiError } from '../api';
import { Button, Failed, Field, Loading, s } from '../ui';

const url: TextInputProps = { keyboardType: 'url', autoCapitalize: 'none', autoCorrect: false, maxLength: 500 };
const FIELDS: (TextInputProps & { name: string; label: string; hint?: string })[] = [
  { name: 'title', label: '서비스 이름', maxLength: 100 },
  { name: 'author', label: '저자', maxLength: 30 },
  { name: 'deploy_url', label: '배포 링크', placeholder: 'https://', ...url },
  { name: 'github_url', label: 'GitHub 링크', placeholder: 'https://github.com/사용자/저장소', ...url },
  { name: 'demo_url', label: '데모 영상', hint: 'mp4·webm 파일 주소는 화면에서 바로 재생됩니다', placeholder: 'https://', ...url },
  { name: 'skills', label: 'Skill Set', hint: '쉼표로 구분 (최대 20개)', autoCorrect: false, maxLength: 700 },
  { name: 'description', label: '설명', hint: '마크다운 지원, 10자 이상', multiline: true, maxLength: 50000, style: { minHeight: 180, textAlignVertical: 'top' } },
];

function Form({ id, initial }: { id: number | null; initial: Record<string, string> }) {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const qc = useQueryClient();
  const [values, setValues] = useState(initial);
  const save = useMutation({
    mutationFn: () => api.save(id, values),
    onSuccess: (r) => {
      for (const key of ['posts', 'post', 'skills']) qc.invalidateQueries({ queryKey: [key] });
      if (id === null) router.replace({ pathname: '/posts/[id]', params: { id: r.id } });
      else router.back();
    },
  });
  const errors = save.error instanceof ApiError ? save.error.errors : {};
  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding" keyboardVerticalOffset={insets.top + 56}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 14, paddingBottom: insets.bottom + 24 }} keyboardShouldPersistTaps="handled">
        {FIELDS.map(({ name, ...f }) => (
          <Field key={name} {...f} value={values[name]} onChangeText={(v) => setValues((o) => ({ ...o, [name]: v }))} error={errors[name]} />
        ))}
        {save.isError && <Text style={s.error} accessibilityRole="alert">{save.error.message}</Text>}
        <Button kind="primary" label={id === null ? '등록' : '저장'} disabled={save.isPending} onPress={() => save.mutate()} />
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

export default function Editor() {
  const params = useLocalSearchParams<{ id?: string }>();
  const id = params.id ? Number(params.id) : null;
  const post = useQuery({ queryKey: ['post', id], queryFn: () => api.post(id!), enabled: id !== null });
  const initial = Object.fromEntries(FIELDS.map(({ name }) => {
    const v = post.data?.[name as 'title' | 'skills'];
    return [name, Array.isArray(v) ? v.join(', ') : (v ?? '')];
  }));
  return (
    <>
      <Stack.Screen options={{ title: id === null ? '서비스 등록' : '서비스 수정' }} />
      {id === null || post.data ? <Form id={id} initial={initial} /> : post.isError ? <Failed message={post.error.message} retry={post.refetch} /> : <Loading />}
    </>
  );
}
