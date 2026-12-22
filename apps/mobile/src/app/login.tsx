import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { login } from '../api';
import { Button, Field } from '../ui';

export default function Login() {
  const router = useRouter();
  const qc = useQueryClient();
  const [password, setPassword] = useState('');
  const submit = useMutation({
    mutationFn: () => login(password),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['me'] });
      router.back();
    },
  });
  return (
    <View style={{ padding: 16, gap: 16 }}>
      <Field label="관리자 비밀번호" value={password} onChangeText={setPassword} secureTextEntry autoFocus autoCapitalize="none" onSubmitEditing={() => password && submit.mutate()} error={submit.error?.message} />
      <Button kind="primary" label="로그인" disabled={!password || submit.isPending} onPress={() => submit.mutate()} />
    </View>
  );
}
