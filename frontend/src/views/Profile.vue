<template>
  <div style="width: 50%">
    <el-card style="max-width: 480px">
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>个人信息</span>
        </div>
      </template>

      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="头像" prop="avatar">
          <el-upload
            class="avatar-uploader"
            :show-file-list="false"
            :http-request="uploadAvatar"
            accept=".jpg,.jpeg,.png,.gif,.webp"
            :before-upload="beforeAvatarUpload"
          >
            <img v-if="form.avatar" :src="imageUrl" class="avatar" />
            <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
          </el-upload>
        </el-form-item>

        <el-form-item label="账号">
          <el-input v-model="form.username" disabled />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" clearable />
        </el-form-item>
        <el-form-item label="角色">
          <el-input :value="roleLabel" disabled />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" clearable />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入手机号" clearable />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">保存修改</el-button>
          <el-button @click="onReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getUserInfo, updateUserInfo } from '@/api/user'
import { uploadFileApi } from '@/api/file'
import { useUser } from '@/utils/user'

const { updateUser } = useUser()

const formRef = ref(null)
const loading = ref(false) // 拉取数据中
const submitting = ref(false) // 保存提交中
const imageUrl = ref('') // 头像预览地址

const form = reactive({
  username: '',
  name: '',
  role: '',
  email: '',
  phone: '',
  avatar: ''
})

// 把后端存的英文角色值映射成中文展示
const roleLabel = computed(() => {
  return form.role === 'admin'
    ? '管理员'
    : form.role === 'student'
      ? '学生'
      : form.role === 'teacher'
        ? '教师'
        : form.role === 'test'
          ? '测试员'
          : '未知角色'
})

const loadUserInfo = async () => {
  loading.value = true
  try {
    const res = await getUserInfo()
    if (res.code === 200) {
      Object.assign(form, res.data)
    }
  } finally {
    loading.value = false
  }
}

// 表单里的 avatar 地址变了，预览图跟着变（回显用）
watch(
  () => form.avatar,
  (val) => {
    imageUrl.value = val || ''
  }
)

// 上传前的格式/大小校验，返回 false 则中断上传
const beforeAvatarUpload = (rawFile) => {
  const imageTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!imageTypes.includes(rawFile.type)) {
    ElMessage.error('只能上传图片')
    return false
  }
  if (rawFile.size / 1024 / 1024 > 2) {
    ElMessage.error('上传图片大小不能超过2M')
    return false
  }
  return true
}

// 自定义上传：走 axios 而不是原生表单，这样才会带上 Token
const uploadAvatar = async (options) => {
  try {
    const res = await uploadFileApi(options.file)
    if (res.code !== 200) {
      ElMessage.error(res.message || '上传失败')
      return
    }

    // 上传成功，立即把头像地址写库，不等点「保存」
    const avatarUrl = res.data.url
    const saveRes = await updateUserInfo({ avatar: avatarUrl })
    if (saveRes.code === 200) {
      imageUrl.value = avatarUrl
      form.avatar = avatarUrl
      updateUser(saveRes.data)
      ElMessage.success('头像上传成功')
    } else {
      ElMessage.error(saveRes.message || '头像保存失败')
    }
  } catch (e) {
    ElMessage.error('上传失败，请稍后重试')
  }
}

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' }]
}

const handleSubmit = async () => {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const res = await updateUserInfo({
      name: form.name,
      email: form.email,
      phone: form.phone,
      avatar: form.avatar
    })
    if (res.code === 200) {
      ElMessage.success('保存成功')
      Object.assign(form, res.data)
      updateUser(res.data)
    } else {
      ElMessage.error(res.message || '保存失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}

const onReset = () => {
  formRef.value?.clearValidate()
  loadUserInfo()
}

onMounted(() => loadUserInfo())
</script>

<style scoped>
.avatar-uploader .avatar {
  width: 120px;
  height: 120px;
  display: block;
  object-fit: cover;
}
</style>
<style>
.avatar-uploader .el-upload {
  width: 120px;
  height: 120px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: var(--el-transition-duration-fast);
}
.avatar-uploader .el-upload:hover {
  border-color: var(--el-color-primary);
}
.el-icon.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 120px;
  height: 120px;
  text-align: center;
}
</style>
