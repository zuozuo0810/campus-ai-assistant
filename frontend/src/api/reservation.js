import request from '@/utils/request'

export function createReservation(data) {
  return request({
    url: '/api/reservations',
    method: 'post',
    data
  })
}

export function getMyReservations(params) {
  return request({
    url: '/api/reservations/my',
    method: 'get',
    params
  })
}
