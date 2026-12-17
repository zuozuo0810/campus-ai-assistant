import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '@/utils/.auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/manager/home' },
    {
      path: '/manager',
      name: 'Layout',
      component: () => import('@/layouts/Layout.vue'),
      children: [
        { path: 'home', name: 'Home', component: () => import('@/views/Home.vue') },
        { path: 'lab', name: 'Lab', component: () => import('@/views/Lab.vue') },
        { path: 'profile', name: 'Profile', component: () => import('@/views/Profile.vue') },
        { path: 'password', name: 'Password', component: () => import('@/views/password.vue') },
        { path: 'user', name: 'User', component: () => import('@/views/User.vue') },
        { path: 'equ', name: 'Equipment', component: () => import('@/views/Equipment.vue') },
        { path: 'lablist', name: 'LabList', component: () => import('@/views/LabList.vue') },
        {
          path: 'lab-equipment',
          name: 'LabEquipment',
          component: () => import('@/views/LabEquipment.vue')
        },
        { path: 'course', name: 'CourseList', component: () => import('@/views/CourseList.vue') },
        {
          path: 'cuisine',
          name: 'CuisineList',
          component: () => import('@/views/CuisineList.vue')
        },
        {
          path: 'schedule',
          name: 'ScheduleAdmin',
          component: () => import('@/views/ScheduleAdmin.vue')
        },
        {
          path: 'my-schedule',
          name: 'ScheduleStudent',
          component: () => import('@/views/ScheduleStudent.vue')
        },
        { path: 'study-plan', name: 'StudyPlan', component: () => import('@/views/StudyPlan.vue') },
        { path: 'chat', name: 'Chat', component: () => import('@/views/chat.vue') }
      ]
    },
    { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
    { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') }
  ]
})

router.beforeEach((to, from) => {
  const token = getToken()
  if (to.path === '/login' || to.path === '/register') {
    return
  }
  return token ? true : '/login'
})

export default router
