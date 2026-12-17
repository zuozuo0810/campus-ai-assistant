import request from '@/utils/request'

export function getGoalList(params) {
  return request({
    url: '/api/goals',
    method: 'get',
    params
  })
}

export function createGoal(data) {
  return request({
    url: '/api/goals',
    method: 'post',
    data
  })
}

export function updateGoal(id, data) {
  return request({
    url: `/api/goals/${id}`,
    method: 'put',
    data
  })
}

export function deleteGoal(id) {
  return request({
    url: `/api/goals/${id}`,
    method: 'delete'
  })
}
