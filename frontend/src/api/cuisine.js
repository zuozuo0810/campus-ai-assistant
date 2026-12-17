import request from '@/utils/request'

export function getCuisinePageList(params) {
  return request({
    url: '/api/cuisines',
    method: 'get',
    params
  })
}

export function getCuisine(id) {
  return request({
    url: `/api/cuisines/${id}`,
    method: 'get'
  })
}

export function createCuisine(data) {
  return request({
    url: '/api/cuisines',
    method: 'post',
    data
  })
}

export function updateCuisine(id, data) {
  return request({
    url: `/api/cuisines/${id}`,
    method: 'put',
    data
  })
}

export function deleteCuisine(id) {
  return request({
    url: `/api/cuisines/${id}`,
    method: 'delete'
  })
}
