<template>
  <el-card style="max-width: 960px">
    <template #header>
      <div style="font-size: 16px; font-weight: bold">
        <span>用户管理</span>
      </div>
    </template>

    <div style="margin-bottom: 10px">
      <el-input
        placeholder="请输入账号或姓名查询"
        v-model="params.keywords"
        clearable
        style="width: 240px; margin-right: 10px"
        @keyup.enter="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button @click="handleReset">重置</el-button>
      <el-button type="success" :icon="Plus" @click="handleCreate">新增</el-button>
    </div>

    <el-table :data="tableData" v-loading="loading" style="width: 100%">
      <el-table-column label="头像" width="80">
        <template #default="{ row }">
          <el-avatar :size="40" :src="row.avatar">
            {{ row.name?.charAt(0) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="username" label="账号" width="140" />
      <el-table-column prop="name" label="姓名" width="120" />
      <el-table-column label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="roleTagType(row.role)">{{ roleLabel(row.role) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
      <el-table-column prop="phone" label="手机号" width="130" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">
            {{ row.status === 1 ? '激活' : '未激活' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 10px; text-align: right">
      <el-pagination
        background
        layout="total, prev, pager, next"
        :total="total"
        :current-page="params.page"
        :page-size="params.pageSize"
        @current-change="handlePageChange"
      />
    </div>
  </el-card>

  <el-dialog v-model="dialogVisible" :title="form.id ? '编辑用户' : '新增用户'" width="480">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
      <el-form-item label="头像" prop="avatar">
        <el-upload
          class="avatar-uploader"
          :show-file-list="false"
          :http-request="uploadAvatar"
          accept=".jpg,.jpeg,.png,.gif,.webp"
          :before-upload="beforeAvatarUpload"
        >
          <img v-if="imageUrl" :src="imageUrl" class="avatar" />
          <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
        </el-upload>
      </el-form-item>

      <el-form-item label="账号" prop="username">
        <el-input v-model="form.username" :disabled="!!form.id" placeholder="请输入账号" />
      </el-form-item>

      <!-- 新增时才显示密码，编辑时不允许在此改密码（应走修改密码页） -->
      <el-form-item v-if="!form.id" label="密码" prop="password">
        <el-input type="password" show-password v-model="form.password" placeholder="6-20位密码" />
      </el-form-item>

      <el-form-item label="姓名" prop="name">
        <el-input v-model="form.name" placeholder="请输入姓名" clearable />
      </el-form-item>

      <el-form-item label="角色" prop="role">
        <el-select v-model="form.role" placeholder="请选择角色" style="width: 100%">
          <el-option label="学生" value="student" />
          <el-option label="教师" value="teacher" />
          <el-option label="测试员" value="test" />
          <el-option label="管理员" value="admin" />
        </el-select>
      </el-form-item>

      <el-form-item label="邮箱" prop="email">
        <el-input v-model="form.email" placeholder="请输入邮箱" clearable />
      </el-form-item>

      <el-form-item label="手机号" prop="phone">
        <el-input v-model="form.phone" placeholder="请输入手机号" clearable />
      </el-form-item>

      <el-form-item label="状态" prop="status">
        <el-radio-group v-model="form.status">
          <el-radio :value="1">激活</el-radio>
          <el-radio :value="0">禁用</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
      <el-button @click="dialogVisible = false">取消</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { createUser, deleteUser, getUserPageList, updateUser } from '@/api/user'
import { uploadFileApi } from '@/api/file'

const params = reactive({
  page: 1,
  pageSize: 10,
  keywords: ''
})

const loading = ref(false)
const submitting = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref(null)
const imageUrl = ref('')

const form = reactive({
  id: null,
  username: '',
  password: '',
  name: '',
  role: 'student',
  email: '',
  phone: '',
  avatar: '',
  status: 1
})

const ROLE_MAP = {
  student: '学生',
  admin: '管理员',
  test: '测试员',
  teacher: '教师'
}

const roleLabel = (role) => ROLE_MAP[role] || role || '未知'
const roleTagType = (role) =>
  role === 'admin'
    ? 'danger'
    : role === 'teacher'
      ? 'warning'
      : role === 'student'
        ? 'primary'
        : 'info'

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度需为 6-20 位', trigger: 'blur' }
  ],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' }]
}

function resetForm() {
  Object.assign(form, {
    id: null,
    username: '',
    password: '',
    name: '',
    role: 'student',
    email: '',
    phone: '',
    avatar: '',
    status: 1
  })
  imageUrl.value = ''
}

function handleCreate() {
  resetForm()
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

function handleEdit(row) {
  resetForm()
  Object.assign(form, {
    id: row.id,
    username: row.username,
    name: row.name,
    role: row.role,
    email: row.email,
    phone: row.phone,
    avatar: row.avatar,
    status: row.status
  })
  imageUrl.value = row.avatar || ''
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

// 头像预览地址跟随表单
watch(
  () => form.avatar,
  (val) => {
    imageUrl.value = val || ''
  }
)

function beforeAvatarUpload(rawFile) {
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

async function uploadAvatar(options) {
  try {
    const res = await uploadFileApi(options.file)
    if (res.code === 200) {
      form.avatar = res.data.url
    } else {
      ElMessage.error(res.message || '上传失败')
    }
  } catch (e) {
    ElMessage.error('上传失败，请稍后重试')
  }
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (form.id) {
      // 编辑：不带 username / password / status，只改允许改的字段
      const res = await updateUser(form.id, {
        name: form.name,
        role: form.role,
        email: form.email,
        phone: form.phone,
        avatar: form.avatar
      })
      if (res.code === 200) {
        ElMessage.success('保存成功')
        dialogVisible.value = false
        load()
      } else {
        ElMessage.error(res.message || '保存失败')
      }
    } else {
      const res = await createUser({
        username: form.username,
        password: form.password,
        name: form.name,
        role: form.role,
        email: form.email,
        phone: form.phone,
        avatar: form.avatar,
        status: form.status
      })
      if (res.code === 200) {
        ElMessage.success('新增成功')
        dialogVisible.value = false
        load()
      } else {
        ElMessage.error(res.message || '新增失败')
      }
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除用户「${row.username}」？`, '提示', {
      type: 'warning'
    })
  } catch {
    return // 用户点了取消
  }

  try {
    const res = await deleteUser(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      // 删的是当前页最后一条时，回退一页
      if (tableData.value.length === 1 && params.page > 1) {
        params.page -= 1
      }
      load()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (e) {
    ElMessage.error('网络异常，请稍后重试')
  }
}

const load = async () => {
  loading.value = true
  try {
    const res = await getUserPageList({
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords
    })
    if (res.code === 200) {
      tableData.value = res.data?.items || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  params.page = 1
  load()
}

const handleReset = () => {
  params.keywords = ''
  params.page = 1
  load()
}

const handlePageChange = (page) => {
  params.page = page
  load()
}

onMounted(() => load())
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
